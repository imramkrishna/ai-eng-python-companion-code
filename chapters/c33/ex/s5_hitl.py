from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class S(TypedDict):
    sql: str
    approved: bool
    result: str


def draft(s: S) -> dict:
    w = get_stream_writer()
    w({"progress": "drafting"})
    return {"sql": "SELECT city, avg(pm25_mean) FROM daily_city_stats GROUP BY city"}


def approve(s: S) -> dict:
    decision = interrupt({"question": "Run this SQL?", "sql": s["sql"]})
    if decision["action"] == "edit":
        return {"sql": decision["sql"], "approved": True}
    return {"approved": decision["action"] == "approve"}


def run(s: S) -> dict:
    return {"result": f"ran: {s['sql']}" if s["approved"] else "skipped"}


b = StateGraph(S)
b.add_node("draft", draft)
b.add_node("approve", approve)
b.add_node("run", run)
b.add_edge(START, "draft")
b.add_edge("draft", "approve")
b.add_edge("approve", "run")
b.add_edge("run", END)
g = b.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "t1"}}
r = g.invoke({"sql": ""}, cfg)
print("invoke v1 keys:", list(r.keys()))
print(r.get("__interrupt__"))
st = g.get_state(cfg)
print("next:", st.next, "interrupts:", st.interrupts)
r2 = g.invoke(Command(resume={"action": "edit", "sql": "SELECT 1"}), cfg)
print(r2)
print("---- v2 invoke")
cfg2 = {"configurable": {"thread_id": "t2"}}
out = g.invoke({"sql": ""}, cfg2, version="v2")
print(type(out), out)
print("---- stream v2")
cfg3 = {"configurable": {"thread_id": "t3"}}
for part in g.stream(
    {"sql": ""}, cfg3, stream_mode=["updates", "custom"], version="v2"
):
    print(part)
print("---- stream v1 multi")
cfg4 = {"configurable": {"thread_id": "t4"}}
for part in g.stream({"sql": ""}, cfg4, stream_mode=["updates", "custom"]):
    print(part)
