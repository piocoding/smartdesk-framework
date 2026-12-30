import logging
import os
import time
import docker
from hal.i2c import FAKE_I2C, open_bus

HOST_SIM_DIR = os.getenv("HOST_SIM_DIR", "")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("device-manager")

I2C_BUS = int(os.getenv("I2C_BUS", "1"))
SIMULATE = os.getenv("SIMULATE", "0")
SCAN_INTERVAL = float(os.getenv("SCAN_INTERVAL", "3"))

# I2C address -> driver image. Add 0x40: "smartdesk/pca9685" when that driver exists.
KNOWN_DRIVERS = {0x48: "smartdesk/ads1115"}
LABEL = "smartdesk.managed"


def scan_bus():
    try:
        bus = open_bus(I2C_BUS)
    except FileNotFoundError:          # the bus is gone, e.g. after `rmmod i2c-stub`
        return set()
    found = set()
    with bus:
        for addr in range(0x03, 0x78):
            try:
                bus.read_byte(addr)
                found.add(addr)
            except OSError:
                pass
    return found


def container_name(addr):
    return f"drv-i2c-{addr:#04x}"


def start_driver(client, addr):
    if FAKE_I2C:
        devices, volumes = [], {HOST_SIM_DIR: {"bind": "/sim", "mode": "ro"}}
    else:
        devices, volumes = [f"/dev/i2c-{I2C_BUS}:/dev/i2c-{I2C_BUS}"], {}
    client.containers.run(
        KNOWN_DRIVERS[addr], name=container_name(addr), detach=True, network_mode="host",
        devices=devices, volumes=volumes,
        environment={"I2C_BUS": str(I2C_BUS), "I2C_ADDRESS": hex(addr), "SIMULATE": SIMULATE,
                     "FAKE_I2C": FAKE_I2C or "", "MQTT_HOST": "localhost"},
        labels={LABEL: "true"})
    log.info("Device found at %#04x -> started %s", addr, container_name(addr))


def stop_driver(client, addr):
    try:
        container = client.containers.get(container_name(addr))
    except docker.errors.NotFound:
        return
    container.stop(timeout=5)
    container.remove()
    log.info("Device at %#04x removed -> stopped %s", addr, container_name(addr))


def main():
    client = docker.from_env()
    running = set()
    for c in client.containers.list(all=True, filters={"label": LABEL}):
        if c.status == "running":                  # keep drivers from before a restart
            running.add(int(c.name.rsplit("-", 1)[1], 16))
        else:
            c.remove()
    log.info("Scanning /dev/i2c-%s every %ss", I2C_BUS, SCAN_INTERVAL)
    unknown_seen = set()
    while True:
        found = scan_bus()
        for addr in found - set(KNOWN_DRIVERS) - unknown_seen:
            log.warning("Unknown I2C device at %#04x (no driver)", addr)
            unknown_seen.add(addr)
        supported = found & set(KNOWN_DRIVERS)
        for addr in supported - running:
            start_driver(client, addr)
            running.add(addr)
        for addr in running - supported:
            stop_driver(client, addr)
            running.discard(addr)
        time.sleep(SCAN_INTERVAL)


if __name__ == "__main__":
    main()