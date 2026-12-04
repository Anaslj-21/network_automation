import pytest
from lib.inventory import load_inventory


def test_missing_key_raises(tmp_path):
    f = tmp_path / "inv.yaml"
    f.write_text("devices:\n  - name: R1\n    device_type: cisco_ios\n")
    with pytest.raises(ValueError, match="host"):
        load_inventory(str(f))


def test_duplicate_name_raises(tmp_path):
    f = tmp_path / "inv.yaml"
    f.write_text(
        "devices:\n"
        "  - {name: R1, host: a, device_type: cisco_ios}\n"
        "  - {name: R1, host: b, device_type: cisco_ios}\n"
    )
    with pytest.raises(ValueError, match="Duplicate"):
        load_inventory(str(f))