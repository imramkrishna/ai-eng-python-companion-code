from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages

DB_URI = "postgresql://postgres:postgres@localhost:5432/c33"


class ChatState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    turns: int


def reply(state: ChatState) -> dict:
    last = state["messages"][-1].content
    n = state.get("turns", 0) + 1
    return {"messages": [AIMessage(f"(turn {n}) You said: {last}")], "turns": n}


builder = StateGraph(ChatState)
builder.add_node("reply", reply)
builder.add_edge(START, "reply")

with PostgresSaver.from_conn_string(DB_URI) as saver:
    saver.setup()  # creates the checkpoint tables once; safe to call again
    graph = builder.compile(checkpointer=saver)
    config = {"configurable": {"thread_id": "ram-1"}}
    graph.invoke({"messages": [HumanMessage("Hello")]}, config)
    out = graph.invoke({"messages": [HumanMessage("Which runbook?")]}, config)
    for m in out["messages"]:
        print(f"{m.type:>5}: {m.content}")
    other = graph.invoke(
        {"messages": [HumanMessage("Hi")]}, {"configurable": {"thread_id": "sita-1"}}
    )
    print("sita turns:", other["turns"])
    print("history (step, source, next, messages, checkpoint id):")
    for snap in graph.get_state_history(config):
        meta, cid = snap.metadata, snap.config["configurable"]["checkpoint_id"]
        n_msgs = len(snap.values["messages"])
        print(meta["step"], meta["source"], snap.next, n_msgs, cid[:13])
