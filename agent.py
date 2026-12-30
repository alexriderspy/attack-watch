"""An AI detective for one computer. It looks things up, writes a report, code checks the report, and a person decides.
python agent.py computer-17"""
import sys
from collections import Counter, defaultdict
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.types import Command, interrupt
from pydantic import BaseModel, Field

from logs import read_log

LOGINS = read_log()
BY_COMPUTER = defaultdict(list)
for login in LOGINS:
    BY_COMPUTER[login.computer].append(login)
NAMES = {computer: tuple(x.name for x in some) for computer, some in BY_COMPUTER.items()}
model = ChatOllama(model="qwen2.5:7b", temperature=0, num_ctx=8192, num_predict=800)
MAX_LOOKUPS = 6


@tool
def login_history(computer: str) -> str:
    """How often this computer tried to log in, when, and if it ever got in."""
    some = BY_COMPUTER[computer]
    if not some:
        return f"There is no {computer} in the log."
    return (f"{computer}: {sum(not x.worked for x in some)} wrong tries, {sum(x.worked for x in some)} successful logins. "
            f"First seen {some[0].time}, last seen {some[-1].time}.")


@tool
def names_tried(computer: str) -> str:
    """Which user names this computer typed, and if those users exist on our server."""
    count = Counter((x.name, x.exists) for x in BY_COMPUTER[computer])
    lines = [f"{name} ({times} times, {'exists' if exists else 'no such user'})" for (name, exists), times in count.most_common(8)]
    return f"{len(count)} different names. Most used: " + ", ".join(lines)


@tool
def same_attack(computer: str) -> str:
    """Other computers that typed exactly the same names, in the same order."""
    twins = [c for c, names in NAMES.items() if names == NAMES.get(computer) and c != computer]
    when = [f"{c} on {BY_COMPUTER[c][0].time:%d %B}" for c in twins[:4]]
    return f"{len(twins)} other computers did exactly the same. " + ", ".join(when)


TOOLS = [login_history, names_tried, same_attack]


class Report(BaseModel):
    wrong_tries: int
    got_in: bool = Field(description="did a login from this computer ever succeed?")
    same_attack_from: int = Field(description="how many other computers did exactly the same")
    verdict: Literal["attacker", "real person"]
    summary: str = Field(min_length=60, description="Two full sentences for a colleague who knows nothing about security. "
                                                    "What did this computer do, and why do you think so?")


class State(TypedDict):
    computer: str
    messages: Annotated[list, add_messages]
    report: Report
    problems: list[str]
    decision: str


RULES = """You are a careful security detective. A computer tried to log in to our server with a wrong password.
Use every tool once, on this computer, before you answer. An attacker guesses names that don't exist, or root, and never gets in.
A real person types their own name, makes a few mistakes, and does get in at some point."""


def start(state: State):
    return {"messages": [SystemMessage(RULES), HumanMessage(f"Look into {state['computer']}.")], "problems": []}


def detective(state: State):
    return {"messages": [model.bind_tools(TOOLS).invoke(state["messages"])]}


def next_step(state: State) -> Literal["tools", "write_report"]:
    lookups = sum(m.type == "tool" for m in state["messages"])
    return "tools" if state["messages"][-1].tool_calls and lookups < MAX_LOOKUPS else "write_report"


def write_report(state: State):
    notes = "\n".join(m.content for m in state["messages"] if m.type == "tool")
    prompt = f"{RULES}\n\nWrite the report about {state['computer']}. Use only these notes:\n{notes}"
    if state["problems"]:
        prompt += f"\nYour last report had mistakes: {state['problems']}"
    return {"report": model.with_structured_output(Report).invoke(prompt)}


def check_report(state: State):
    """No AI in here. We count again in the log, and compare."""
    some, report, problems = BY_COMPUTER[state["computer"]], state["report"], []
    truth = {"wrong_tries": sum(not x.worked for x in some), "got_in": any(x.worked for x in some),
             "same_attack_from": sum(n == NAMES[state["computer"]] for n in NAMES.values()) - 1}
    for box, real in truth.items():
        if getattr(report, box) != real:
            problems.append(f"{box}: you wrote {getattr(report, box)}, the log says {real}")
    return {"problems": problems}


def after_check(state: State) -> Literal["write_report", "ask_person"]:
    return "write_report" if state["problems"] else "ask_person"


def ask_person(state: State):
    if state["report"].verdict == "real person":
        return {"decision": "leave them alone"}
    answer = interrupt({"question": f"Block {state['computer']}?", "report": state["report"].model_dump()})
    if answer == "yes":
        with open("out/blocklist.txt", "a") as file:
            file.write(state["computer"] + "\n")
    return {"decision": "blocked" if answer == "yes" else "not blocked"}


graph = StateGraph(State)
for node in (start, detective, write_report, check_report, ask_person):
    graph.add_node(node.__name__, node)
graph.add_node("tools", ToolNode(TOOLS))
graph.add_edge(START, "start")
graph.add_edge("start", "detective")
graph.add_conditional_edges("detective", next_step)
graph.add_edge("tools", "detective")
graph.add_edge("write_report", "check_report")
graph.add_conditional_edges("check_report", after_check)
graph.add_edge("ask_person", END)
app = graph.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    config = {"configurable": {"thread_id": "1"}, "recursion_limit": 30}
    for step in app.stream({"computer": sys.argv[1]}, config, stream_mode="updates"):
        for name, change in step.items():
            print(f"\n[{name}]")
            if name == "__interrupt__":
                print(change[0].value["question"])
            elif change and "messages" in change:
                for m in change["messages"]:
                    print(m.content or [(c["name"], c["args"]) for c in m.tool_calls])
            elif change:
                print({k: (v.model_dump() if hasattr(v, "model_dump") else v) for k, v in change.items()})
    if app.get_state(config).next:
        print(app.invoke(Command(resume=input("yes or no? ")), config)["decision"])
