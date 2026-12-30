from abc import ABC, abstractmethod
from datetime import datetime, timezone


def now_iso():
    return datetime.now(timezone.utc).isoformat()


class Device(ABC):
    def __init__(self, device_id, name, bus, address):
        self.device_id = device_id
        self.name = name
        self.bus = bus
        self.address = address

    def setup(self):
        """Prepare the hardware. Override if needed."""

    def close(self):
        """Release the hardware. Override if needed."""

    def sim_set(self, values: dict):
        """Simulation only: change simulated inputs. Override in drivers that fake values."""

    @abstractmethod
    def describe(self) -> dict:
        """Return the device description published on devices/<id>/meta."""


class Sensor(Device):
    interval_s = 2.0

    @abstractmethod
    def read(self) -> list:
        """Return a list of readings: [{"metric", "value", "unit", "ts"}]."""


class Actuator(Device):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.state = {}

    @abstractmethod
    def execute(self, command: dict) -> bool:
        """Carry out a command such as {"action": "on"}. Return True if it worked."""

    def get_state(self) -> dict:
        return self.state