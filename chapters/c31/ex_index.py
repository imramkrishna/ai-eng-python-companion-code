from services.atlas_ai.rag.lc_index import (
    MarkdownDirectoryLoader,
    build_memory_store,
    split_markdown,
)
from tests.fakes import HashingEmbeddings

docs = MarkdownDirectoryLoader("data/docs").load()
chunks = split_markdown(docs)
print(f"{len(docs)} docs -> {len(chunks)} chunks")
print(chunks[1].id, "->", chunks[1].metadata["h2"])
print(sorted(chunks[1].metadata))

store = build_memory_store(chunks, HashingEmbeddings())
hits = store.similarity_search_with_score(
    "How fast must I rotate a leaked API key?", k=3
)
for doc, score in hits:
    print(f"{score:.3f}  {doc.id:<28} {doc.metadata['h2']}")

retriever = store.as_retriever(search_kwargs={"k": 2})
for doc in retriever.invoke("minimum hours for a daily PM2.5 category"):
    print(doc.id, "|", doc.metadata["h2"])
