import json
import logging
import os
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
from sqlmodel import Session
from .db import engine
from .models import Alert, Device

log = logging.getLogger("uvicorn.error")


def now():
    return datetime.now(timezone.utc)


def handle_meta(device_id, meta):
    with Session(engine) as session:
        device = session.get(Device, device_id)
        if device is None:
            if not meta.get("bus", "").startswith("i2c"):
                log.warning("Ignoring unregistered %s device %s", meta.get("bus"), device_id)
                return
            device = Device(device_id=device_id, name=meta.get("name", device_id), type=meta["type"],
                            bus=meta["bus"], address_or_pin=meta["address"],
                            registered_at=now())                                   # CREATE
            log.info("Discovered new device %s", device_id)
        device.model = meta.get("model")
        device.capabilities = {k: meta[k] for k in ("readings", "units", "commands") if k in meta}
        device.last_seen = now()
        session.add(device)
        session.commit()


def handle_status(device_id, status):
    with Session(engine) as session:
        device = session.get(Device, device_id)
        if device is None:
            return
        previous = device.status
        device.status = status                                                   # UPDATE
        device.last_seen = now()
        session.add(device)
        if previous == "online" and status == "offline":
            session.add(Alert(device_id=device_id, type="device_offline", priority="high",
                              message=f"{device.name} went offline",
                              created_at=now(), updated_at=now()))               # CREATE
        session.commit()


def on_connect(client, userdata, flags, reason_code, properties):
    # meta is subscribed first so a new device exists before its status arrives
    client.subscribe([("devices/+/meta", 1), ("devices/+/status", 1)])
    log.info("Connected to MQTT broker")


def on_message(client, userdata, msg):
    try:
        _, device_id, kind = msg.topic.split("/")
        if kind == "meta":
            handle_meta(device_id, json.loads(msg.payload))
        elif kind == "status":
            handle_status(device_id, msg.payload.decode())
    except Exception:
        log.exception("Could not handle %s", msg.topic)


def start():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="registry-service")
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect_async(os.getenv("MQTT_HOST", "localhost"), int(os.getenv("MQTT_PORT", "1883")))
    client.loop_start()
    return client