from fakes import RuleChatModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from memory_graph import MemoryContext, build_graph
from scripted import responder

store = InMemoryStore()  # no index needed: consent is off, so nothing is searched
graph = build_graph(checkpointer=InMemorySaver(), store=store)
ctx = MemoryContext("user-9", RuleChatModel(responder=responder), memory_enabled=False)
config = {"configurable": {"thread_id": "long"}}

for turn in range(1, 7):
    question = f"Question {turn} about Dharan PM2.5"
    state = graph.invoke({"messages": [("user", question)]}, config, context=ctx)
    print(
        f"turn {turn}: {len(state['messages'])} messages in state, "
        f"summary={state.get('summary', '')!r}"
    )
print("memories stored with consent off:", store.search(("memories", "user-9")))
