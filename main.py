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


# keep your existing run_validation() here, unchanged


def process_device(dev, dry_run, backup_only):
    """Runs in a worker thread. Returns (name, status, details)."""
    name = dev["name"]
    try:
        lines = render_config(dev["vars_file"], dev["templates"])
        with get_connection(dev) as conn:
            path = backup_config(conn, name)
            log.info("%s: backup saved to %s", name, path)
            if backup_only:
                return name, "BACKUP OK", []
            push_config(conn, lines, dry_run)
            if dry_run:
                return name, "DRY RUN", lines
            problems = run_validation(conn, dev["vars_file"])
            log.info("%s: validation problems: %s", name, problems)
            return name, ("PASS" if not problems else "FAIL"), problems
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
@click.option("--inventory", default="inventory.yaml")
@click.option("--device", help="Run on one device only")
@click.option("--dry-run", is_flag=True, help="Show config, do not apply")
@click.option("--backup-only", is_flag=True)
@click.option("--workers", default=5, help="Parallel connections")
def main(inventory, device, dry_run, backup_only, workers):
    logfile = setup_logging()
    devices = load_inventory(inventory)
    if device:
        devices = [d for d in devices if d["name"] == device]
        if not devices:
            raise click.ClickException(f"No device named '{device}'")

    log.info("Run started: %d devices, dry_run=%s", len(devices), dry_run)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(
            lambda d: process_device(d, dry_run, backup_only), devices))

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