import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import click
import yaml
from netmiko import NetmikoAuthenticationException, NetmikoTimeoutException

from lib.inventory import load_inventory
from lib.render import render_config
from lib.connect import get_connection
from lib.backup import backup_config
from lib.push import push_config, ConfigPushError
from lib.validate import validate_loopbacks, validate_vlans
from lib.diff import missing_lines
from lib.rollback import build_rollback

log = logging.getLogger("netauto")


def setup_logging():
    Path("logs").mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = Path("logs") / f"run_{stamp}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(threadName)s] %(message)s",
        handlers=[logging.FileHandler(path, encoding="utf-8")],
    )
    logging.getLogger("paramiko").setLevel(logging.WARNING)
    return path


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


def process_device(dev, dry_run, backup_only, simulate_failure):
    """Runs in a worker thread. Returns (name, status, details)."""
    name = dev["name"]
    try:
        desired = render_config(dev["vars_file"], dev["templates"])
        with get_connection(dev) as conn:
            path = backup_config(conn, name)
            before = path.read_text(encoding="utf-8")
            log.info("%s: backup saved to %s", name, path)
            if backup_only:
                return name, "BACKUP OK", []

            changes = missing_lines(desired, before)
            if not changes:
                log.info("%s: already matches, nothing to send", name)
                return name, "NO CHANGE", []
            if dry_run:
                push_config(conn, changes, dry_run=True)
                return name, "DRY RUN", changes

            push_config(conn, changes, save=False)  # running config only
            problems = run_validation(conn, dev["vars_file"])
            if simulate_failure:
                problems.append("simulated validation failure")
            log.info("%s: validation problems: %s", name, problems)

            if not problems:
                conn.save_config()
                return name, "PASS", []

            undo = build_rollback(changes, before)
            log.warning("%s: validation failed, rolling back: %s", name, undo)
            try:
                push_config(conn, undo, save=False)
            except ConfigPushError as e:
                log.error("%s: ROLLBACK FAILED: %s", name, e)
                return name, "FAIL (ROLLBACK FAILED)", problems + [str(e)]
            return name, "FAIL (rolled back)", problems
    except NetmikoAuthenticationException:
        log.error("%s: authentication failed", name)
        return name, "ERROR (authentication failed)", []
    except NetmikoTimeoutException:
        log.error("%s: unreachable or timed out", name)
        return name, "ERROR (unreachable)", []
    except ConfigPushError as e:
        log.error("%s: config rejected: %s", name, e)
        return name, "ERROR (config rejected)", [str(e)]
    except Exception as e:
        log.exception("%s: unexpected error", name)
        return name, f"ERROR ({type(e).__name__})", [str(e)]


@click.command()
@click.option("--inventory", default="inventory.yaml", help="Inventory file")
@click.option("--device", help="Run on one device only")
@click.option("--dry-run", is_flag=True, help="Show config, do not apply")
@click.option("--backup-only", is_flag=True, help="Only save backups")
@click.option("--workers", default=5, help="Parallel connections")
@click.option("--simulate-failure", is_flag=True, hidden=True,
              help="Force validation to fail, to test rollback")
def main(inventory, device, dry_run, backup_only, workers, simulate_failure):
    logfile = setup_logging()
    devices = load_inventory(inventory)
    if device:
        devices = [d for d in devices if d["name"] == device]
        if not devices:
            raise click.ClickException(f"No device named '{device}'")

    log.info("Run started: %d devices, dry_run=%s", len(devices), dry_run)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(
            lambda d: process_device(d, dry_run, backup_only, simulate_failure),
            devices))

    click.echo("\n=== Summary ===")
    for name, status, details in results:
        click.echo(f"{name}: {status}")
        for d in details:
            click.echo(f"    {d}")
    click.echo(f"\nLog: {logfile}")
    if any(s.startswith(("FAIL", "ERROR")) for _, s, _ in results):
        sys.exit(1)


if __name__ == "__main__":
    main()