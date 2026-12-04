from lib.diff import parse_blocks


def build_rollback(sent_lines, before_text):
    """Lines that undo what was sent, based on the pre-change config."""
    sent = parse_blocks(sent_lines)
    before = parse_blocks(before_text.splitlines())
    undo = []
    for parent in reversed(list(sent)):
        if parent not in before:
            undo.append("no " + parent)  # block didn't exist: remove it
        else:
            undo.append(parent)  # block existed: re-send its old lines
            undo += [" " + c for c in before[parent]]
    return undo