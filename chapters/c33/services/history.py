"""Inspect, then replay a thread's checkpoints (time travel)."""

from textwrap import fill

from langgraph.checkpoint.postgres import PostgresSaver

from atlas_ai.graph.atlas_graph import AtlasContext, build_atlas_graph
from tests.fakes import FakeRetriever, FlakyAnalyst, scripted_model

DB_URI = "postgresql://postgres:postgres@localhost:5432/c33"
config = {"configurable": {"thread_id": "7:conv-43"}}

with PostgresSaver.from_conn_string(DB_URI) as saver:
    graph = build_atlas_graph(checkpointer=saver)
    history = list(graph.get_state_history(config))  # newest first
    for snap in reversed(history):
        print(f"step {snap.metadata['step']:>2}  next={snap.next}")

    # Fork from the checkpoint just before the first draft and replay it
    # with a different model: earlier steps are reused, not re-run.
    before = next(s for s in reversed(history) if s.next == ("generate",))
    ctx = AtlasContext(
        7,
        scripted_model("Page Field Ops; 72 h are buffered [1]."),
        FakeRetriever(),
        FlakyAnalyst(),
    )
    replay = graph.invoke(None, before.config, context=ctx)
    print(replay["answer"])
    print(fill(" > ".join(replay["trace"]), 80))
    print("checkpoints now:", len(list(graph.get_state_history(config))))
