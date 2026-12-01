import logging

log = logging.getLogger(__name__)

ERROR_MARKERS = (
    "% Invalid input",
    "% Incomplete command",
    "% Ambiguous command",
    "% Unknown command",
)


class ConfigPushError(Exception):
    pass


def push_config(conn, lines, dry_run=False):
    if dry_run:
        log.info("DRY RUN: would send %d lines", len(lines))
        return "\n".join(lines)

    output = conn.send_config_set(lines)

    errors = [l for l in output.splitlines() if any(m in l for m in ERROR_MARKERS)]
    if errors:
        raise ConfigPushError("Device rejected config:\n" + "\n".join(errors))

    conn.save_config()
    return output