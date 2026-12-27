"""A three-step job that survives a hard crash: run it twice and it resumes."""

import operator
import os
import sys
import time
from typing import Annotated, TypedDict

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph

DB_URL = os.environ.get(
    "CHECKPOINT_DB_URL", "postgresql://postgres:postgres@localhost:5432/c48"
)
CONFIG = {"configurable": {"thread_id": "weekly-report-2025-w03"}}


class Job(TypedDict, total=False):
    week: str
    rows: int
    analysis: str
    log: Annotated[list[str], operator.add]


def fetch(state: Job) -> Job:
    time.sleep(0.5)  # pretend this is a slow, expensive warehouse query
    return {"rows": 840, "log": [f"fetch ran (pid {os.getpid()})"]}


def analyze(state: Job) -> Job:
    if os.environ.get("CRASH") == "1":
        print(f"  analyze: simulating a hard crash in pid {os.getpid()}")
        os._exit(1)  # no exception handling, no cleanup: like a killed pod
    return {"analysis": f"{state['rows']} rows analyzed", "log": ["analyze ran"]}


def publish(state: Job) -> Job:
    return {"log": [f"publish ran: {state['analysis']}"]}


builder = StateGraph(Job)
for node in (fetch, analyze, publish):
    builder.add_node(node)
builder.add_edge(START, "fetch")
builder.add_edge("fetch", "analyze")
builder.add_edge("analyze", "publish")
builder.add_edge("publish", END)

with PostgresSaver.from_conn_string(DB_URL) as saver:
    saver.setup()
    graph = builder.compile(checkpointer=saver)
    snapshot = graph.get_state(CONFIG)
    if snapshot.next:  # a previous run stopped part-way
        log = snapshot.values["log"]
        print(f"resuming thread at {snapshot.next}, log so far: {log}")
        final = graph.invoke(None, CONFIG, durability="sync")  # None = continue
    elif snapshot.values:
        sys.exit("thread already finished")
    else:
        print("starting fresh")
        start = {"week": "2025-W03", "log": []}
        final = graph.invoke(start, CONFIG, durability="sync")
    print("final log:", final["log"])
