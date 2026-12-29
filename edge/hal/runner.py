import json, os, signal, time
import paho.mqtt.client as mqtt
from .device import Sensor, Actuator


class DriverRunner:
    def __init__(self, device):
        self.device = device
        self.base = f"devices/{device.device_id}"
        self.host = os.getenv("MQTT_HOST", "localhost")
        self.port = int(os.getenv("MQTT_PORT", "1883"))
        self.running = True
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=device.device_id)
        self.client.will_set(f"{self.base}/status", "offline", qos=1, retain=True)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        client.publish(f"{self.base}/meta", json.dumps(self.device.describe()), qos=1, retain=True)
        client.publish(f"{self.base}/status", "online", qos=1, retain=True)
        if isinstance(self.device, Actuator):
            client.subscribe(f"{self.base}/cmd", qos=1)

    def _on_message(self, client, userdata, msg):
        command = json.loads(msg.payload)
        ok = self.device.execute(command)
        client.publish(f"{self.base}/ack",
                       json.dumps({"action": command.get("action"), "result": "ok" if ok else "failed"}), qos=1)

    def _stop(self, *args):
        self.running = False

    def run(self):
        signal.signal(signal.SIGTERM, self._stop)
        signal.signal(signal.SIGINT, self._stop)
        self.device.setup()
        self.client.connect(self.host, self.port, keepalive=10)
        self.client.loop_start()
        try:
            while self.running:
                if isinstance(self.device, Sensor):
                    for reading in self.device.read():
                        self.client.publish(f"{self.base}/telemetry", json.dumps(reading))
                    time.sleep(self.device.interval_s)
                else:
                    time.sleep(0.5)
        finally:
            info = self.client.publish(f"{self.base}/status", "offline", qos=1, retain=True)
            info.wait_for_publish(2)
            self.client.loop_stop()
            self.client.disconnect()
            self.device.close()
