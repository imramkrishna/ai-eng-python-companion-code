from langgraph.checkpoint.memory import InMemorySaver

from atlas_ai.graph.atlas_graph import AtlasContext, build_atlas_graph
from tests.fakes import FakeRetriever, FlakyAnalyst, scripted_model

graph = build_atlas_graph(checkpointer=InMemorySaver())
for mode in ("sync", "async", "exit"):
    config = {"configurable": {"thread_id": f"durability-{mode}"}}
    ctx = AtlasContext(
        7,
        scripted_model("docs", "1", "Page Field Ops [1]."),
        FakeRetriever(),
        FlakyAnalyst(),
    )
    graph.invoke(
        {"question": "Who do we page when a station dies?"},
        config,
        context=ctx,
        durability=mode,
    )
    saved = len(list(graph.get_state_history(config)))
    print(f"{mode:>5}: {saved} checkpoints")
