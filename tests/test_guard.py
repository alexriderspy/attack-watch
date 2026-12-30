import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from guard import count_guard, points_guard
from logs import LINE, REPEATED, Login


def tries(names, worked=False, exists=True):
    return [Login(i, datetime(2016, 12, 10) + timedelta(seconds=i), "computer-1", n, worked, exists) for i, n in enumerate(names)]


def test_squashed_lines_are_counted():
    text = "Dec 10 07:13:56 LabSZ sshd[1]: message repeated 5 times: [ Failed password for root from 10.0.0.1 port 1 ssh2]"
    assert LINE.search(text)[3] == "root" and REPEATED.search(text)[1] == "5"


def test_four_typos_are_fine():
    assert not count_guard(tries(["anna"] * 4)) and not points_guard(tries(["anna"] * 4))


def test_a_name_nobody_has_is_blocked_at_once():
    assert points_guard(tries(["admin"], exists=False)) and not count_guard(tries(["admin"], exists=False))


def test_a_login_clears_the_score():
    some = tries(["anna"] * 4) + tries(["anna"], worked=True) + tries(["anna"] * 4)
    assert not points_guard(some)
