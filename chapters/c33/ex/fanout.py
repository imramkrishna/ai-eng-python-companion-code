import operator
from dataclasses import dataclass
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, RetryPolicy, Send


@dataclass(frozen=True)
class RunContext:
    owner_id: int
    cities: tuple[str, ...] = ("kathmandu", "pokhara", "dharan")


class CheckState(TypedDict):
    findings: Annotated[list[str], operator.add]
    summary: str


class CityTask(TypedDict):  # the private input of one fanned-out task
    city: str


def plan(state: CheckState, runtime: Runtime[RunContext]) -> Command[Literal["check"]]:
    owner = runtime.context.owner_id
    return Command(
        update={"findings": [f"plan: owner {owner}"]},
        goto=[Send("check", {"city": c}) for c in runtime.context.cities],
    )


failures = {"pokhara": 1}  # pretend Pokhara's query times out once


def check(task: CityTask) -> dict:
    if failures.get(task["city"], 0) > 0:
        failures[task["city"]] -= 1
        raise ConnectionError("warehouse connection reset")
    return {"findings": [f"{task['city']}: 24 hourly readings"]}


def summarize(state: CheckState) -> dict:
    return {"summary": f"{len(state['findings']) - 1} cities checked"}


builder = StateGraph(CheckState, context_schema=RunContext)
builder.add_node("plan", plan)
builder.add_node(
    "check",
    check,
    retry_policy=RetryPolicy(
        max_attempts=3, initial_interval=0.1, retry_on=ConnectionError
    ),
)
builder.add_node("summarize", summarize)
builder.add_edge(START, "plan")
builder.add_edge("check", "summarize")
builder.add_edge("summarize", END)
graph = builder.compile()

result = graph.invoke({"findings": []}, context=RunContext(owner_id=7))
for line in result["findings"]:
    print(line)
print(result["summary"])
