import os
import time
from hal.i2c import open_bus
from hal.device import Sensor, now_iso
from hal.runner import DriverRunner

I2C_BUS = int(os.getenv("I2C_BUS", "1"))
ADDRESS = int(os.getenv("I2C_ADDRESS", "0x48"), 16)
CONFIG = 0xC383   # single-shot, AIN0 vs GND, ±4.096 V range, 128 samples/s


def swap(word):   # the ADS1115 sends the high byte first; smbus expects the low byte first
    return ((word & 0xFF) << 8) | (word >> 8)


class ADS1115(Sensor):
    interval_s = 3.0

    def describe(self):
        return {"type": "sensor", "model": "ADS1115", "bus": f"i2c-{I2C_BUS}", "address": hex(ADDRESS),
                "readings": ["air_quality"], "units": {"air_quality": "V"}}

    def setup(self):
        self.i2c = open_bus(I2C_BUS)

    def read(self):
        self.i2c.write_word_data(ADDRESS, 0x01, swap(CONFIG))     # start a conversion
        time.sleep(0.01)
        raw = swap(self.i2c.read_word_data(ADDRESS, 0x00))      # read the result
        if raw > 0x7FFF:
            raw -= 0x10000
        volts = raw * 4.096 / 32768
        return [{"metric": "air_quality", "value": round(volts, 3), "unit": "V", "ts": now_iso()}]

    def close(self):
        self.i2c.close()


if __name__ == "__main__":
    DriverRunner(ADS1115(f"ads1115-{ADDRESS:#04x}", "Air quality ADC", f"i2c-{I2C_BUS}", hex(ADDRESS))).run()