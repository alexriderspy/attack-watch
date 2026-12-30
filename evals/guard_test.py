"""python evals/guard_test.py : picks the points on December only, then tests both guards on January, which played no part in the choice."""
import sys
from datetime import datetime
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from guard import POINTS, count_guard, points_guard
from logs import read_log


def score(guard, logins):
    people = {x.computer for x in logins if x.worked}
    attackers = {x.computer for x in logins} - people
    blocked = guard(logins)
    tries = [x for x in logins if x.computer in attackers]
    got_through, stopped = 0, set()
    for x in tries:
        got_through += x.computer not in stopped
        if blocked.get(x.computer) is x:
            stopped.add(x.computer)
    return dict(attackers=len(attackers), blocked=len(attackers & blocked.keys()), wrong_passwords=len(tries),
                got_through=got_through, people=len(people), people_locked_out=len(people & blocked.keys()))


def pick_points(december):
    """Try 25 tables of points. Keep the one that blocks the most attackers without locking out more people than the usual rule."""
    allowed, best = score(count_guard, december)["people_locked_out"], None
    for no_such_user, root in product(range(1, 6), repeat=2):
        table = {"no such user": no_such_user, "root": root, "typo": 1}
        result = score(lambda some: points_guard(some, table=table), december)
        if result["people_locked_out"] <= allowed and (best is None or result["blocked"] > best[0]):
            best = (result["blocked"], table)
    return best[1]


if __name__ == "__main__":
    logins, new_year = read_log(), datetime(2017, 1, 1)
    december, january = [x for x in logins if x.time < new_year], [x for x in logins if x.time >= new_year]
    print("picked on December:", pick_points(december), "| in guard.py:", POINTS)
    for part, some in (("December", december), ("January", january), ("all", logins)):
        for guard in (count_guard, points_guard):
            print(f"{part:9} {guard.__name__:13}", score(guard, some))
