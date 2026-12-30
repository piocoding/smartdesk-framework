import json
import logging
import math
import os
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
from sqlmodel import Session
from .db import engine
from .models import Reading

log = logging.getLogger("uvicorn.error")


def parse_time(ts):
    """Use the driver's timestamp if it is valid, otherwise the time it arrived."""
    try:
        t = datetime.fromisoformat(ts)
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return datetime.now(timezone.utc)


def validate(data):
    metric = str(data["metric"])
    value = float(data["value"])
    if not metric or len(metric) > 30:
        raise ValueError("metric name missing or too long")
    if not math.isfinite(value):
        raise ValueError("value is not a number")
    unit = data.get("unit")
    return metric, value, (str(unit)[:10] if unit else None)


def on_connect(client, userdata, flags, reason_code, properties):
    client.subscribe("devices/+/telemetry", qos=0)
    log.info("Connected to MQTT broker")


def on_message(client, userdata, msg):
    device_id = msg.topic.split("/")[1]
    try:
        data = json.loads(msg.payload)
        metric, value, unit = validate(data)
    except (ValueError, KeyError, TypeError) as e:
        log.warning("Rejected reading from %s: %s", device_id, e)
        return
    try:
        with Session(engine) as session:
            session.add(Reading(device_id=device_id, metric=metric, value=value, unit=unit,
                                recorded_at=parse_time(data.get("ts"))))          # CREATE
            session.commit()
    except Exception:
        log.exception("Could not save reading from %s", device_id)


def start():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="telemetry-service")
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect_async(os.getenv("MQTT_HOST", "localhost"), int(os.getenv("MQTT_PORT", "1883")))
    client.loop_start()
    return client