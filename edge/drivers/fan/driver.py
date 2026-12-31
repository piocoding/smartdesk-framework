import os
from gpiozero import OutputDevice
from hal.device import Actuator
from hal.runner import DriverRunner

FAN_PIN = int(os.getenv("FAN_PIN", "18"))


class Fan(Actuator):
    def describe(self):
        return {"type": "actuator", "model": "relay-fan", "bus": "gpio", "address": f"GPIO{FAN_PIN}",
                "commands": ["on", "off"]}

    def setup(self):
        self.relay = OutputDevice(FAN_PIN, active_high=True, initial_value=False)
        self.state = {"power": "off"}

    def execute(self, command):
        action = command.get("action")
        if action == "on":
            self.relay.on()
        elif action == "off":
            self.relay.off()
        else:
            return False
        self.state = {"power": "on" if self.relay.value else "off"}   # read back from the pin
        return True

    def close(self):
        self.relay.close()


if __name__ == "__main__":
    DriverRunner(Fan("fan-1", "Desk fan", "gpio", f"GPIO{FAN_PIN}")).run()
    