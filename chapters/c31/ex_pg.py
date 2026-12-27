from langchain_postgres import Column, PGEngine, PGVectorStore
from langchain_postgres.v2.indexes import HNSWIndex

from services.atlas_ai.rag.lc_index import MarkdownDirectoryLoader, split_markdown
from tests.fakes import HashingEmbeddings

URL = "postgresql+psycopg://postgres:postgres@localhost:5432/c31"
TABLE = "lc_chunks"

engine = PGEngine.from_connection_string(url=URL)
engine.init_vectorstore_table(
    table_name=TABLE,
    vector_size=1536,
    metadata_columns=[
        Column("source", "TEXT"),
        Column("owner_id", "INTEGER"),
    ],
    id_column=Column("id", "TEXT"),
    overwrite_existing=True,
)
store = PGVectorStore.create_sync(
    engine=engine,
    embedding_service=HashingEmbeddings(),
    table_name=TABLE,
    metadata_columns=["source", "owner_id"],
    id_column="id",
)

chunks = split_markdown(MarkdownDirectoryLoader("data/docs").load())
for chunk in chunks:
    chunk.metadata["owner_id"] = 1
ids = store.add_documents(chunks)
print(len(ids), "rows written")
print(len(store.add_documents(chunks)), "rows upserted again")
store.apply_vector_index(HNSWIndex())  # cosine HNSW, like Chapter 29

hits = store.similarity_search(
    "How fast must I rotate a leaked API key?",
    k=2,
    filter={"owner_id": {"$eq": 1}},
)
for doc in hits:
    print(doc.metadata["source"], "|", doc.metadata["h2"])
print(store.similarity_search("API key", k=2, filter={"owner_id": {"$eq": 2}}))
