from hal.device import Sensor, now_iso
from hal.runner import DriverRunner
from hal.sim import SIMULATE, SimValue


class DHT11(Sensor):
    interval_s = 3.0

    def describe(self):
        return {"type": "sensor", "model": "DHT11", "bus": "gpio", "address": "GPIO4",
                "readings": ["temperature", "humidity"], "units": {"temperature": "C", "humidity": "%"}}

    def setup(self):
        if SIMULATE:
            self.temp = SimValue(27.0)
            self.hum = SimValue(60.0, noise=1.0, step=2.0)
        else:
            import adafruit_dht, board
            self.sensor = adafruit_dht.DHT11(board.D4)

    def read(self):
        if SIMULATE:
            t, h = self.temp.next(), self.hum.next()
        else:
            try:
                t, h = self.sensor.temperature, self.sensor.humidity
            except RuntimeError:          # the DHT11 often misses a read; try again next time
                return []
        ts = now_iso()
        return [{"metric": "temperature", "value": t, "unit": "C", "ts": ts},
                {"metric": "humidity", "value": h, "unit": "%", "ts": ts}]

    def sim_set(self, values):
        if "temperature" in values:
            self.temp.set_target(values["temperature"])
        if "humidity" in values:
            self.hum.set_target(values["humidity"])

    def close(self):
        if not SIMULATE:
            self.sensor.exit()


if __name__ == "__main__":
    DriverRunner(DHT11("dht11-1", "Desk temperature", "gpio", "GPIO4")).run()