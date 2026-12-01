import yaml

REQUIRED_KEYS = ("name", "host", "device_type")


def load_inventory(path):
    with open(path) as f:
        data = yaml.safe_load(f)

    if not data or "devices" not in data:
        raise ValueError(f"{path}: missing top-level 'devices' key")

    devices = data["devices"]
    seen = set()

    for i, dev in enumerate(devices, start=1):
        missing = [k for k in REQUIRED_KEYS if k not in dev]
        if missing:
            raise ValueError(f"Device #{i}: missing {', '.join(missing)}")
        if dev["name"] in seen:
            raise ValueError(f"Duplicate device name: {dev['name']}")
        seen.add(dev["name"])

    return devices