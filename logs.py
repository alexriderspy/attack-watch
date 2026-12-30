"""Turns the log file into a list of logins. Real addresses and people's names are swapped for simple ones."""
import re
from dataclasses import dataclass
from datetime import datetime

LINE = re.compile(r"(Failed|Accepted) password for (invalid user )?(.*?) from (\S+) port")
REPEATED = re.compile(r"message repeated (\d+) times")     # the server squashes the same line into one


@dataclass
class Login:
    line: int           # which line of the file
    time: datetime
    computer: str       # who is knocking
    name: str           # the user name they typed
    worked: bool        # did they get in?
    exists: bool        # is there a user with that name on our server?


def read_log(path="data/SSH.log"):
    logins = []
    for number, text in enumerate(open(path, errors="replace"), start=1):
        found = LINE.search(text)
        if not found:
            continue
        year = 2017 if text.startswith("Jan") else 2016          # the log does not write the year, so we pick one
        time = datetime.strptime(f"{year} {text[:15]}", "%Y %b %d %H:%M:%S")
        repeated = REPEATED.search(text)
        for _ in range(int(repeated[1]) if repeated else 1):
            logins.append(Login(number, time, found[4], found[3], found[1] == "Accepted", not found[2]))
    logins.sort(key=lambda login: login.time)
    return hide_names(logins)


def hide_names(logins):
    people, computers = {}, {}
    for login in logins:
        if login.worked:
            people.setdefault(login.name, f"person-{len(people) + 1}")
    for login in logins:
        login.name = people.get(login.name, login.name)
        login.computer = computers.setdefault(login.computer, f"computer-{len(computers) + 1}")
    return logins
