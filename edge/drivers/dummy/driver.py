import random
from hal.device import Sensor, now_iso
from hal.runner import DriverRunner


class DummyTemperature(Sensor):
    def describe(self):
        return {"type": "sensor", "model": "dummy", "bus": self.bus, "address": self.address,
                "readings": ["temperature"], "units": {"temperature": "C"}}

    def read(self):
        return [{"metric": "temperature", "value": round(random.uniform(26, 32), 1),
                 "unit": "C", "ts": now_iso()}]


if __name__ == "__main__":
    DriverRunner(DummyTemperature("dummy-temp-1", "Dummy temperature", "none", "-")).run()