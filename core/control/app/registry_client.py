import os
import httpx

REGISTRY_URL = os.getenv("REGISTRY_URL", "http://registry:8000")


class RegistryUnavailable(Exception):
    pass


def get_device(device_id):
    """Ask the registry service for a device. Returns None if it does not exist."""
    try:
        r = httpx.get(f"{REGISTRY_URL}/registry/devices/{device_id}", timeout=2)
    except httpx.HTTPError as e:
        raise RegistryUnavailable(str(e))
    if r.status_code == 404:
        return None
    if r.status_code != 200:
        raise RegistryUnavailable(f"registry answered {r.status_code}")
    return r.json()


def set_mode(device_id, mode):
    try:
        r = httpx.patch(f"{REGISTRY_URL}/registry/devices/{device_id}", json={"mode": mode}, timeout=2)
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise RegistryUnavailable(str(e))