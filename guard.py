"""Two guards. They see one login at a time, like in real life, and decide when to block a computer."""
from collections import defaultdict
from datetime import timedelta


def count_guard(logins, limit=5, minutes=10):
    """The usual rule: 5 wrong passwords in 10 minutes, and you're out."""
    recent, blocked = defaultdict(list), {}
    for login in logins:
        if login.computer in blocked or login.worked:
            continue
        window = login.time - timedelta(minutes=minutes)
        recent[login.computer] = [t for t in recent[login.computer] if t > window] + [login.time]
        if len(recent[login.computer]) >= limit:
            blocked[login.computer] = login
    return blocked


POINTS = {"no such user": 5, "root": 5, "typo": 1}


def points(login, table=POINTS):
    """How strange is this one try?"""
    if not login.exists:
        return table["no such user"]     # nobody here has that name
    if login.name == "root":
        return table["root"]             # the boss account, every attacker's favourite
    return table["typo"]                 # a real name with a wrong password


def points_guard(logins, limit=5, table=POINTS):
    score, blocked = defaultdict(int), {}
    for login in logins:
        if login.computer in blocked:
            continue
        if login.worked:
            score[login.computer] = 0
            continue
        score[login.computer] += points(login, table)
        if score[login.computer] >= limit:
            blocked[login.computer] = login
    return blocked
