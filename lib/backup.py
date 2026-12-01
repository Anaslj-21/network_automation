from datetime import datetime
from pathlib import Path


def backup_config(conn, device_name):
    Path("backups").mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = Path("backups") / f"{device_name}_{stamp}.cfg"
    config = conn.send_command("show running-config", read_timeout=60)
    path.write_text(config, encoding="utf-8")
    return path