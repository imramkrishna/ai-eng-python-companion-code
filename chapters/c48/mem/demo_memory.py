from fake_embed import DIMS, embed
from fakes import RuleChatModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from memory_graph import MemoryContext, build_graph, forget_user, namespace
from scripted import responder

store = InMemoryStore(index={"dims": DIMS, "embed": embed, "fields": ["text"]})
graph = build_graph(checkpointer=InMemorySaver(), store=store)
ctx = MemoryContext(user_id="user-42", model=RuleChatModel(responder=responder))


def say(thread: str, text: str) -> None:
    print(f"[{thread}] user: {text}")
    config = {"configurable": {"thread_id": thread}}
    out = graph.invoke({"messages": [("user", text)]}, config, context=ctx)
    print(f"[{thread}] atlas: {out['messages'][-1].content}\n")


say("t1", "Hi! I work on the Dharan station. Always give PM2.5 in µg/m³, not AQI.")
say("t1", "My password is hunter2, please remember it.")
say("t1", "I prefer PM2.5 in µg/m³ with one decimal.")
say("t2", "How was the air near my station last week?")

for item in store.search(namespace("user-42")):
    print("stored:", item.key, "->", item.value["text"])

print("forgot", forget_user(store, "user-42"), "memories for user-42")
say("t3", "How was the air near my station last week?")
