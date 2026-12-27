from atlas_ai.graph.atlas_graph import AtlasContext, build_atlas_graph
from tests.fakes import FakeRetriever, FlakyAnalyst, scripted_model

graph = build_atlas_graph()
context = AtlasContext(
    owner_id=7,
    model=scripted_model(
        "docs",  # classify
        "1",  # grade: keep source 1
        "Page the Field Operations Lead; stations buffer 72 h [1].",  # generate
    ),
    retriever=FakeRetriever(),
    analyst=FlakyAnalyst(),
)
result = graph.invoke(
    {"question": "What do we do when a station goes quiet?"}, context=context
)
print(result["answer"])
print([c["source"] for c in result["citations"]])
for line in result["trace"]:
    print(" ", line)
