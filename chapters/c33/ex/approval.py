from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class ReportState(TypedDict):
    sql: str
    approved: bool
    result: str


def draft(state: ReportState) -> dict:
    return {"sql": "SELECT city, avg(pm25_mean) FROM daily_city_stats GROUP BY city"}


def approve(state: ReportState) -> dict:
    # Pauses the run here; the value is shown to the human.
    decision = interrupt({"question": "Run this query?", "sql": state["sql"]})
    if decision["action"] == "edit":
        return {"sql": decision["sql"], "approved": True}
    return {"approved": decision["action"] == "approve"}


def run(state: ReportState) -> dict:
    return {"result": f"ran: {state['sql']}" if state["approved"] else "skipped"}


builder = StateGraph(ReportState)
builder.add_node("draft", draft)
builder.add_node("approve", approve)
builder.add_node("run", run)
builder.add_edge(START, "draft")
builder.add_edge("draft", "approve")
builder.add_edge("approve", "run")
builder.add_edge("run", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "report-2025-03"}}
paused = graph.invoke({"sql": ""}, config, version="v2")
print(type(paused).__name__, "->", paused.interrupts[0].value["question"])
print("waiting at:", graph.get_state(config).next)

# ...minutes or days later, in another process with the same checkpointer:
edited = "SELECT city, avg(pm25_mean) FROM daily_city_stats WHERE city = 'Dharan'"
done = graph.invoke(
    Command(resume={"action": "edit", "sql": edited}), config, version="v2"
)
print(done.value["result"])
