import operator
from typing import Annotated, TypedDict

from langgraph.graph import START, StateGraph


class State(TypedDict):
    q: str
    log: Annotated[list[str], operator.add]


inner = StateGraph(State)
inner.add_node("rewrite", lambda s: {"q": s["q"].upper(), "log": ["inner.rewrite"]})
inner.add_edge(START, "rewrite")

outer = StateGraph(State)
outer.add_node("inner", inner.compile())  # a compiled graph is a valid node
outer.add_node("answer", lambda s: {"log": ["answer"]})
outer.add_edge(START, "inner")
outer.add_edge("inner", "answer")

print(outer.compile().invoke({"q": "hello", "log": ["start"]})["log"])
