import logging
import sys

import click
import yaml

from lib.inventory import load_inventory
from lib.render import render_config
from lib.connect import get_connection
from lib.backup import backup_config
from lib.push import push_config
from lib.validate import validate_loopbacks, validate_vlans


def run_validation(conn, vars_file):
    """Return a list of problems. Empty list means PASS."""
    with open(vars_file) as f:
        data = yaml.safe_load(f)
    problems = []
    if "vlans" in data:
        missing = validate_vlans(conn, data["vlans"])
        problems += [f"VLAN {v['id']} missing" for v in missing]
    if "loopbacks" in data:
        problems += validate_loopbacks(conn, data["loopbacks"])
    return problems


@click.command()
@click.option("--inventory", default="inventory.yaml", help="Inventory file")
@click.option("--device", help="Run on one device only")
@click.option("--dry-run", is_flag=True, help="Show config, do not apply")
@click.option("--backup-only", is_flag=True, help="Only save backups")
def main(inventory, device, dry_run, backup_only):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    devices = load_inventory(inventory)

    if device and device not in [d["name"] for d in devices]:
        raise click.ClickException(f"No device named '{device}' in {inventory}")

    results = {}
    for dev in devices:
        if device and dev["name"] != device:
            continue
        name = dev["name"]
        click.echo(f"\n=== {name} ===")
        try:
            lines = render_config(dev["vars_file"], dev["templates"])
            with get_connection(dev) as conn:
                path = backup_config(conn, name)
                click.echo(f"Backup saved: {path}")
                if backup_only:
                    results[name] = "BACKUP OK"
                    continue

                click.echo(push_config(conn, lines, dry_run))
                if dry_run:
                    results[name] = "DRY RUN"
                    continue

                problems = run_validation(conn, dev["vars_file"])
                results[name] = "PASS" if not problems else "FAIL"
                for p in problems:
                    click.echo(f"  - {p}")
        except Exception as e:
            results[name] = f"ERROR ({type(e).__name__}: {e})"

    click.echo("\n=== Summary ===")
    for name, status in results.items():
        click.echo(f"{name}: {status}")
    if any(s.startswith(("FAIL", "ERROR")) for s in results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()