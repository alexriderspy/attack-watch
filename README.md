# Attack watch

A guard that spots brute-force attacks in a real server log, and an AI agent that explains each attacker to a person.

- `get_data.py` downloads the log (Loghub, CC BY 4.0, https://zenodo.org/records/8196385)
- `logs.py` turns the lines into logins, and swaps real addresses and user names for simple ones
- `guard.py` the usual rule (5 wrong passwords in 10 minutes) and a guard that gives points for strange tries
- `agent.py` a LangGraph agent that looks up one computer, writes a report, checks it with code, and asks before it blocks
- `evals/` tests for both, `tests/` unit tests

## Run it

    pip install -r requirements.txt
    ollama pull qwen2.5:7b
    mkdir -p data out
    python get_data.py
    python evals/guard_test.py
    python agent.py computer-23

## Results of the guard

The points were picked on December only. January was kept away until the end.

| | attackers blocked | wrong passwords that got through | real people locked out |
|---|---|---|---|
| January, usual rule | 235 of 350 | 1,587 of 249,336 | 0 of 26 |
| January, points | 349 of 350 | 350 of 249,336 | 1 of 26 |
| whole log, usual rule | 664 of 1,000 | 6,095 of 344,605 | 1 of 42 |
| whole log, points | 998 of 1,000 | 1,007 of 344,605 | 2 of 42 |

## Results of the AI detective (qwen2.5:7b)

23 computers: 8 loud attackers, 8 quiet ones, 7 real people. 20 of 23 verdicts were right. 3 reports had a wrong number the first time, and `check_report` caught all 3. It called two quiet attackers a real person, and one real person an attacker, so a person decides.

An "attacker" here is a computer that typed wrong passwords and never got in. This is a learning project, only for defence.

Log: Jieming Zhu, Shilin He, Pinjia He, Jinyang Liu, Michael R. Lyu. Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics. ISSRE, 2023. https://github.com/logpai/loghub
