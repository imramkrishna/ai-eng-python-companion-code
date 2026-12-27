from typing import TypedDict
from langgraph.graph import START, StateGraph
from langgraph.errors import InvalidUpdateError


class S(TypedDict):
    note: str


b = StateGraph(S)
b.add_node("a", lambda s: {"note": "from a"})
b.add_node("b", lambda s: {"note": "from b"})
b.add_edge(START, "a")
b.add_edge(START, "b")
try:
    b.compile().invoke({"note": ""})
except InvalidUpdateError as e:
    print(str(e).splitlines()[0])
