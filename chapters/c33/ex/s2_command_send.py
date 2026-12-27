import operator
from dataclasses import dataclass
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, RetryPolicy, Send


@dataclass
class Ctx:
    owner_id: int
    cities: tuple[str, ...] = ("kathmandu", "pokhara", "dharan")


class State(TypedDict):
    question: str
    findings: Annotated[list[str], operator.add]
    summary: str


class CityTask(TypedDict):
    city: str


def plan(state: State, runtime: Runtime[Ctx]) -> Command[Literal["check_city"]]:
    sends = [Send("check_city", {"city": c}) for c in runtime.context.cities]
    return Command(
        update={"findings": [f"plan for owner {runtime.context.owner_id}"]}, goto=sends
    )


ATTEMPTS = {"n": 0}


def check_city(task: CityTask) -> dict:
    if task["city"] == "pokhara" and ATTEMPTS["n"] < 1:
        ATTEMPTS["n"] += 1
        raise ConnectionError("warehouse timeout")
    return {"findings": [f"{task['city']}: ok"]}


def summarize(state: State) -> dict:
    return {"summary": f"{len(state['findings'])} findings"}


b = StateGraph(State, context_schema=Ctx)
b.add_node("plan", plan)
b.add_node(
    "check_city",
    check_city,
    retry_policy=RetryPolicy(
        max_attempts=3, initial_interval=0.01, retry_on=ConnectionError
    ),
)
b.add_node("summarize", summarize)
b.add_edge(START, "plan")
b.add_edge("check_city", "summarize")
b.add_edge("summarize", END)
g = b.compile()
print(g.invoke({"question": "x"}, context=Ctx(owner_id=7)))
print(ATTEMPTS)
