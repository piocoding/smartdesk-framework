import json
import os

FAKE_I2C = os.getenv("FAKE_I2C")          # e.g. /sim/fake_i2c.json; empty = use the real bus


class FakeBus:
    """Behaves like smbus2.SMBus, but the chips live in a JSON file: {"0x48": {"0": 0}}."""

    def __init__(self, path):
        self.path = path

    def _registers(self, addr):
        try:
            with open(self.path) as f:
                chips = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            chips = {}
        if hex(addr) not in chips:
            raise OSError(121, "Remote I/O error")    # the same error a missing real chip gives
        return chips[hex(addr)]

    def read_byte(self, addr):
        self._registers(addr)
        return 0

    def read_word_data(self, addr, reg):
        return int(self._registers(addr).get(str(reg), 0))

    def write_word_data(self, addr, reg, value):
        self._registers(addr)                         # accepted; the simulated chip ignores config writes

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def open_bus(bus_number):
    if FAKE_I2C:
        return FakeBus(FAKE_I2C)
    from smbus2 import SMBus
    return SMBus(bus_number)