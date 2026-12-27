import operator
from typing import Annotated, TypedDict

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task
from langgraph.graph import START, StateGraph

model = GenericFakeChatModel(messages=iter([AIMessage("Dharan was Moderate.")]))


class S(TypedDict):
    q: str
    a: str
    log: Annotated[list[str], operator.add]


def gen(s: S) -> dict:
    return {"a": model.invoke(s["q"]).content, "log": ["gen"]}


b = StateGraph(S)
b.add_node("gen", gen)
b.add_edge(START, "gen")
g = b.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "m"}}
for part in g.stream({"q": "x"}, cfg, stream_mode="messages", version="v2"):
    chunk, meta = part["data"]
    print(repr(chunk.content), meta["langgraph_node"])

# time travel: fork from the checkpoint before gen
hist = list(g.get_state_history(cfg))
before = [h for h in hist if h.next == ("gen",)][0]
model2 = None
new_cfg = g.update_state(before.config, {"q": "forked question"})
print("fork cfg:", list(new_cfg["configurable"]))
print(g.get_state(new_cfg).values, g.get_state(new_cfg).next)


# subgraph as node (shared keys)
class Inner(TypedDict):
    q: str
    log: Annotated[list[str], operator.add]


ib = StateGraph(Inner)
ib.add_node("rewrite", lambda s: {"q": s["q"].upper(), "log": ["inner.rewrite"]})
ib.add_edge(START, "rewrite")
inner = ib.compile()
ob = StateGraph(S)
ob.add_node("inner", inner)
ob.add_node("gen2", lambda s: {"a": s["q"], "log": ["gen2"]})
ob.add_edge(START, "inner")
ob.add_edge("inner", "gen2")
og = ob.compile()
print(og.invoke({"q": "hello", "log": []}))
for p in og.stream({"q": "hi"}, stream_mode="updates", subgraphs=True, version="v2"):
    print(p["ns"], p["data"])


@task
def double(x: int) -> int:
    return x * 2


@entrypoint(checkpointer=InMemorySaver())
def wf(nums: list[int]) -> int:
    futures = [double(n) for n in nums]
    return sum(f.result() for f in futures)


print(wf.invoke([1, 2, 3], {"configurable": {"thread_id": "f"}}))
print(
    g.invoke({"q": "y"}, {"configurable": {"thread_id": "d"}}, durability="exit")
    if False
    else ""
)
print("DUP:", og.invoke({"q": "hello", "log": ["start"]})["log"])
