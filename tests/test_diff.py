from lib.diff import missing_lines
from lib.rollback import build_rollback

DESIRED = [
    "interface Loopback100",
    " description Test",
    " ip address 10.0.0.1 255.255.255.255",
]
RUNNING = """hostname X
!
interface Loopback1
 description Test
 ip address 1.1.1.1 255.255.255.255
!
end"""


def test_missing_block_is_fully_sent():
    assert missing_lines(DESIRED, RUNNING) == DESIRED


def test_description_elsewhere_does_not_count():
    # " description Test" exists under Loopback1, not Loopback100
    assert " description Test" in missing_lines(DESIRED, RUNNING)


def test_no_change_when_present():
    running = "\n".join(DESIRED)
    assert missing_lines(DESIRED, running) == []


def test_only_missing_child_is_sent():
    running = "interface Loopback100\n description Test"
    assert missing_lines(DESIRED, running) == [
        "interface Loopback100",
        " ip address 10.0.0.1 255.255.255.255",
    ]


def test_no_shutdown_satisfied_by_absence():
    desired = ["interface Gi0/1", " no shutdown"]
    running = "interface Gi0/1\n description x"
    assert missing_lines(desired, running) == []


def test_rollback_removes_new_block():
    changes = missing_lines(DESIRED, RUNNING)
    assert build_rollback(changes, RUNNING) == ["no interface Loopback100"]