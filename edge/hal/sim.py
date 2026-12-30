import os
import random

SIMULATE = os.getenv("SIMULATE", "0") == "1"


class SimValue:
    """A simulated reading that moves slowly towards a target, with small noise."""

    def __init__(self, start, noise=0.2, step=0.5):
        self.value = start
        self.target = start
        self.noise = noise
        self.step = step

    def set_target(self, target):
        self.target = float(target)

    def next(self):
        diff = self.target - self.value
        self.value += max(-self.step, min(self.step, diff))
        return round(self.value + random.uniform(-self.noise, self.noise), 1)