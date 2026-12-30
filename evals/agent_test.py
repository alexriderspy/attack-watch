"""python evals/agent_test.py : 24 computers. Does the detective tell attackers and real people apart, and are its numbers right?"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import agent as A

people = [c for c, some in A.BY_COMPUTER.items() if any(x.worked for x in some) and any(not x.worked for x in some)]
attackers = [c for c, some in A.BY_COMPUTER.items() if not any(x.worked for x in some)]
random.seed(7)
biggest = sorted(attackers, key=lambda c: -len(A.BY_COMPUTER[c]))[:8]
quiet = random.sample([c for c in attackers if len(A.BY_COMPUTER[c]) <= 5], 8)
rows = []
for group, some in (("loud attacker", biggest), ("quiet attacker", quiet), ("real person", people)):
    for computer in some:
        truth = "real person" if group == "real person" else "attacker"
        first = None
        config = {"configurable": {"thread_id": computer}, "recursion_limit": 30}
        try:
            for step in A.app.stream({"computer": computer}, config, stream_mode="updates"):
                if first is None and "check_report" in step:
                    first = step["check_report"]["problems"]
                    first_report = A.app.get_state(config).values["report"]
            state = A.app.get_state(config).values
            tools = [c["name"] for m in state["messages"] if m.type == "ai" for c in m.tool_calls]
            row = dict(group=group, computer=computer, right=state["report"].verdict == truth, first_right=first_report.verdict == truth,
                       first_mistakes=first, tools=tools, report=state["report"].model_dump())
        except Exception as error:
            row = dict(group=group, computer=computer, right=False, first_right=False, first_mistakes=first, error=repr(error)[:200])
        rows.append(row)
        Path("out/agent.json").write_text(json.dumps(rows, indent=1))
        print({k: v for k, v in row.items() if k != "report"}, row.get("report", {}).get("summary"), flush=True)
for group in ("loud attacker", "quiet attacker", "real person"):
    g = [r for r in rows if r["group"] == group]
    print(group, "right:", sum(r["right"] for r in g), "of", len(g), "| numbers right at the first try:", sum(r["first_mistakes"] == [] for r in g))
