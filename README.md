# Network Config Automation with Python

A command-line tool that configures network devices from YAML files instead of manual SSH sessions. You describe the desired state in YAML, the tool turns it into device config with Jinja2 templates, compares it with the running config, and sends only the missing lines over SSH using Netmiko. It backs up each device before changing it, checks the result, and undoes the change if the check fails.

I built it as a portfolio project to practice safe, repeatable network changes: data in YAML, formatting in templates, and Python only moving things around.

## How it works

inventory -> templates -> diff -> SSH push -> validate -> save or roll back

1. Load and check the device inventory.
2. Render the config from the device's YAML vars and templates.
3. Save a timestamped backup of the running config.
4. Compare the desired config with the running config and keep only the missing lines.
5. Push those lines without saving them to startup.
6. Validate that the change took effect.
7. If validation passes, save to startup. If it fails, roll back.

## Features

- YAML inventory with validation
- Jinja2 templates that fail loudly on missing variables
- Backup before every change
- Dry-run mode
- Diff before applying, so a second run changes nothing
- Device error detection with the full device output in the error message
- Post-change validation with PASS or FAIL per device
- Automatic rollback when validation fails
- Parallel execution, where one failed device does not stop the others
- Log file for every run
- Credentials read from environment variables only
- pytest tests that need no device

## Quick start

Requirements: Python 3.10 or newer and a Cisco IOS or IOS XE device reachable over SSH.

```
git clone https://github.com/YOUR_USERNAME/network-automation.git
cd network-automation
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

On macOS or Linux, activate with `source venv/bin/activate` instead.

Set your credentials as environment variables. On Windows PowerShell, use single quotes, because double quotes make PowerShell expand any `$` in a password:

```
$env:NET_USER='admin'
$env:NET_PASS='YourPassword'
```

On macOS or Linux:

```
export NET_USER=admin
export NET_PASS='YourPassword'
```

Describe your device in `inventory.yaml`:

```
devices:
  - name: R1
    host: 192.168.1.1
    device_type: cisco_ios
    vars_file: vars/r1.yaml
    templates:
      - loopbacks.j2
```

Describe its desired state in `vars/r1.yaml`:

```
loopbacks:
  - id: 100
    description: Automation-Test
    ip: 10.100.100.1
    mask: 255.255.255.255
```

Preview, then apply:

```
python main.py --dry-run
python main.py
```

Options:

- `--dry-run`: show the lines that would be sent, change nothing
- `--device NAME`: run on one device only
- `--backup-only`: save backups and stop
- `--workers N`: number of parallel connections (default 5)
- `--inventory FILE`: use a different inventory file

The exit code is 1 if any device ends in FAIL or ERROR.

## Example output

Dry run (nothing is sent):

![Dry run](docs/images/dry-run.png)

Real run (validation passed, config saved):

![Real run](docs/images/real-run.png)

Second run (the device already matches, so nothing is sent):

![No change](docs/images/no-change.png)

Rollback (validation was forced to fail, and the change was undone):

![Rollback](docs/images/rollback.png)

Tests:

![Tests](docs/images/tests.png)

## Tests

```
python -m pytest -v
```

The tests cover rendering, the diff logic, rollback generation and inventory validation. They need no credentials and make no network connections.

## Limitations

- All live testing ran on one Cisco IOS XE router (Catalyst 8000V) in the Cisco DevNet always-on sandbox, using loopback interfaces only.
- The VLAN and access-port templates and the VLAN validation were tested for rendering and logic only. They were never applied to a real switch, because I could not get the Cisco Modeling Labs sandbox VPN working.
- Only Cisco IOS-style syntax is supported.
- Rollback fully removes blocks that the push created. For a block that already existed, it restores overwritten values but does not delete lines the push added.
- Parallel execution was tested only with duplicate entries pointing at one router and one unreachable address.
- There is no locking, so two runs against the same device at once can collide.
- This is a lab and learning project, not a production tool.

## What I learned

- Keeping data, templates and logic separate makes config changes simple data edits.
- A push with no error is not proof the config took effect, so validation is its own step.
- Dry runs, backups and diffs make changes safe to preview and repeat.
- PowerShell expands `$` inside double quotes, which can silently truncate a password.

## Next steps

- Test the VLAN workflow on real or virtual switches
- Add a second vendor
- Try NAPALM or Nornir
- Store backups in Git
- Schedule nightly backups
- Add compliance checks