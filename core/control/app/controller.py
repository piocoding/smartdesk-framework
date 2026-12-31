import json
import logging
import os
import threading
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
from sqlmodel import Session, select
from . import registry_client
from .db import engine
from .models import ActuatorAction, Threshold

log = logging.getLogger("uvicorn.error")
ACK_TIMEOUT_S = 5


def now():
    return datetime.now(timezone.utc)


class Controller:
    """Reads telemetry, applies thresholds with hysteresis and commands actuators."""

    def __init__(self):
        self.lock = threading.Lock()
        self.state = {}       # actuator -> "on" / "off", as confirmed by its last ack
        self.demand = {}      # (actuator, metric) -> True if that metric wants the actuator on
        self.pending = {}     # actuator -> (action_id, timer) while waiting for an ack
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="control-service")
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    # ---------- MQTT ----------
    def start(self):
        self.client.connect_async(os.getenv("MQTT_HOST", "localhost"), int(os.getenv("MQTT_PORT", "1883")))
        self.client.loop_start()

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        client.subscribe([("devices/+/telemetry", 0), ("devices/+/ack", 1)])
        log.info("Connected to MQTT broker")

    def _on_message(self, client, userdata, msg):
        try:
            _, device_id, kind = msg.topic.split("/")
            data = json.loads(msg.payload)
            if kind == "telemetry":
                self.handle_reading(data["metric"], float(data["value"]))
            elif kind == "ack":
                self.handle_ack(device_id, data)
        except Exception:
            log.exception("Could not handle %s", msg.topic)

    # ---------- automatic control ----------
    def wanted(self, actuator):
        with self.lock:
            on = any(want for (dev, _), want in self.demand.items() if dev == actuator)
        return "on" if on else "off"

    def handle_reading(self, metric, value):
        with Session(engine) as session:
            rules = session.exec(select(Threshold).where(Threshold.metric == metric)).all()   # READ
        for rule in rules:
            key = (rule.device_id, metric)
            with self.lock:
                if value >= rule.on_value:            # hysteresis: switch on at on_value,
                    self.demand[key] = True
                elif value <= rule.off_value:         # switch off only at the lower off_value
                    self.demand[key] = False
            self.apply_auto(rule.device_id, self.wanted(rule.device_id), value)

    def apply_auto(self, actuator, wanted, value=None):
        with self.lock:
            if self.state.get(actuator) == wanted or actuator in self.pending:
                return
        try:
            device = registry_client.get_device(actuator)
        except registry_client.RegistryUnavailable:
            log.warning("Registry unavailable, skipping auto control of %s", actuator)
            return
        if device is None or device["mode"] != "auto" or device["status"] != "online":
            return
        self.send(actuator, wanted, "auto", value)

    def forget(self, actuator, metric):
        with self.lock:
            self.demand.pop((actuator, metric), None)

    # ---------- commands and acks ----------
    def is_pending(self, actuator):
        with self.lock:
            return actuator in self.pending

    def send(self, actuator, action, trigger, value=None):
        with Session(engine) as session:
            row = ActuatorAction(device_id=actuator, action=action, value=value,
                                 trigger=trigger, created_at=now())
            session.add(row)                                                    # CREATE
            session.commit()
            session.refresh(row)
        timer = threading.Timer(ACK_TIMEOUT_S, self._ack_timeout, args=(actuator, row.action_id))
        with self.lock:
            self.pending[actuator] = (row.action_id, timer)
        timer.start()
        self.client.publish(f"devices/{actuator}/cmd", json.dumps({"action": action}), qos=1)
        log.info("Sent %s to %s (%s)", action, actuator, trigger)
        return row.action_id

    def handle_ack(self, actuator, ack):
        ok = ack.get("result") == "ok"
        with self.lock:
            entry = self.pending.pop(actuator, None)
            if ok:
                self.state[actuator] = (ack.get("state") or {}).get("power", ack.get("action"))
        if entry:
            action_id, timer = entry
            timer.cancel()
            self._set_result(action_id, "ok" if ok else "failed")

    def _ack_timeout(self, actuator, action_id):
        with self.lock:
            entry = self.pending.get(actuator)
            if not entry or entry[0] != action_id:
                return
            del self.pending[actuator]
        log.warning("No ack from %s for action %s", actuator, action_id)
        self._set_result(action_id, "timeout")

    def _set_result(self, action_id, result):
        with Session(engine) as session:
            row = session.get(ActuatorAction, action_id)
            if row:
                row.result = result                                             # UPDATE
                session.add(row)
                session.commit()

    def snapshot(self, actuator):
        with self.lock:
            return {"device_id": actuator,
                    "power": self.state.get(actuator, "unknown"),
                    "waiting_for_ack": actuator in self.pending,
                    "demand": {m: want for (dev, m), want in self.demand.items() if dev == actuator}}