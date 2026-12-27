from textwrap import fill

from atlas_ai.graph.atlas_graph import AtlasContext, build_atlas_graph
from tests.fakes import FakeRetriever, FlakyAnalyst, scripted_model

graph = build_atlas_graph()

# A vague question: the first search finds nothing, the model rewrites it,
# and the first draft cites a source that does not exist.
retriever = FakeRetriever()
context = AtlasContext(
    owner_id=7,
    model=scripted_model(
        "docs",
        "station heartbeat missing",  # rewrite
        "1",  # grade
        "Call the on-call engineer [3].",  # bad citation
        "Page the Field Operations Lead [1].",
    ),
    retriever=retriever,
    analyst=FlakyAnalyst(),
)
result = graph.invoke({"question": "What if a box stops talking?"}, context=context)
print(fill(" > ".join(result["trace"]), 80))
print(retriever.calls)
print(result["answer"])

# A question that needs both branches, with a warehouse that fails once.
analyst = FlakyAnalyst(failures=1)
context = AtlasContext(
    owner_id=7,
    model=scripted_model("both", "1", "Page the Field Operations Lead [1]."),
    retriever=FakeRetriever(),
    analyst=analyst,
)
result = graph.invoke(
    {"question": "Dharan's PM2.5 in March, and who is paged if a station dies?"},
    context=context,
)
print(fill(" > ".join(result["trace"]), 80))
print("analyst calls:", analyst.calls)
print(result["answer"])
