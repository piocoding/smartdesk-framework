"""Plug, unplug and set simulated I2C chips.

  python3 tools/fake_i2c.py plug 0x48
  python3 tools/fake_i2c.py set 0x48 2.5      # ADS1115 reading in volts
  python3 tools/fake_i2c.py unplug 0x48
  python3 tools/fake_i2c.py list
"""
import json
import os
import sys

PATH = os.path.join(os.path.dirname(__file__), "..", "sim-data", "fake_i2c.json")


def load():
    try:
        with open(PATH) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save(chips):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(chips, f, indent=2)
    os.replace(tmp, PATH)                  # swap in one step so a driver never reads half a file


def volts_to_word(volts):                  # ADS1115 at ±4.096 V, byte-swapped like smbus returns it
    raw = int(volts / 4.096 * 32768) & 0xFFFF
    return ((raw & 0xFF) << 8) | (raw >> 8)


command, args = sys.argv[1], sys.argv[2:]
chips = load()
if command == "plug":
    chips[hex(int(args[0], 16))] = {"0": 0}
elif command == "unplug":
    chips.pop(hex(int(args[0], 16)), None)
elif command == "set":
    chips[hex(int(args[0], 16))]["0"] = volts_to_word(float(args[1]))
elif command != "list":
    sys.exit(__doc__)
save(chips)
print(json.dumps(chips, indent=2))