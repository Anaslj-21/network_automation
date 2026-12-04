def parse_blocks(lines):
    """Turn config lines into {parent line: [child lines]}."""
    blocks = {}
    parent = None
    for raw in lines:
        if not raw.strip() or raw.strip().startswith("!"):
            continue
        if raw[0] == " ":
            if parent is not None:
                blocks[parent].append(raw.strip())
        else:
            parent = raw.strip()
            blocks.setdefault(parent, [])
    return blocks


def _satisfied(child, existing_children):
    # "no shutdown" never appears in a running config. It is satisfied
    # when there is no "shutdown" line in the block.
    if child == "no shutdown":
        return "shutdown" not in existing_children
    return child in existing_children


def missing_lines(desired_lines, running_text):
    """Return only the lines the device doesn't already have."""
    desired = parse_blocks(desired_lines)
    running = parse_blocks(running_text.splitlines())
    out = []
    for parent, children in desired.items():
        have = running.get(parent)
        if have is None:
            out.append(parent)
            out += [" " + c for c in children]
            continue
        missing = [c for c in children if not _satisfied(c, have)]
        if missing:
            out.append(parent)
            out += [" " + c for c in missing]
    return out