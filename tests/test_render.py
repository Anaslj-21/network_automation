from lib.render import render_config


def test_vlans_render(tmp_path, monkeypatch):
    vars_file = tmp_path / "sw.yaml"
    vars_file.write_text(
        "vlans:\n  - id: 10\n    name: USERS\n  - id: 20\n    name: VOICE\n"
    )
    lines = render_config(str(vars_file), ["vlan.j2"])
    assert "vlan 10" in lines
    assert " name USERS" in lines
    assert "vlan 20" in lines


def test_loopback_renders():
    lines = render_config("vars/r1.yaml", ["loopbacks.j2"])
    assert lines[0].startswith("interface Loopback")
    assert any("ip address" in l for l in lines)