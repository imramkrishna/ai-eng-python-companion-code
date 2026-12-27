from typing import TypedDict
from langgraph.errors import GraphRecursionError
from langgraph.graph import START, StateGraph


class S(TypedDict):
    n: int


def bump(s: S) -> dict:
    return {"n": s["n"] + 1}


b = StateGraph(S)
b.add_node("bump", bump)
b.add_edge(START, "bump")
b.add_conditional_edges("bump", lambda s: "bump")  # never stops
g = b.compile()
try:
    g.invoke({"n": 0}, {"recursion_limit": 25})
except GraphRecursionError as e:
    print(type(e).__name__, str(e)[:200])
from langgraph._internal._config import DEFAULT_RECURSION_LIMIT

print(DEFAULT_RECURSION_LIMIT)
