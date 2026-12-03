import re


def validate_vlans(conn, expected_vlans):
    """Return the VLANs that are missing. Empty list means success."""
    output = conn.send_command("show vlan brief")
    present = set(re.findall(r"^(\d+)\s", output, re.MULTILINE))
    return [v for v in expected_vlans if str(v["id"]) not in present]


def validate_loopbacks(conn, expected_loopbacks):
    """Return a list of problem descriptions. Empty list means success."""
    problems = []
    for lb in expected_loopbacks:
        name = f"Loopback{lb['id']}"
        out = conn.send_command(f"show running-config interface {name}")

        if f"interface {name}" not in out:
            problems.append(f"{name}: not found")
            continue
        if f"description {lb['description']}" not in out:
            problems.append(f"{name}: wrong or missing description")
        if f"ip address {lb['ip']} {lb['mask']}" not in out:
            problems.append(f"{name}: wrong or missing IP address")
    return problems