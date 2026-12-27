from langchain_postgres import PGEngine, PGVectorStore

from services.atlas_ai.rag.lc_store import owner_retriever
from tests.fakes import HashingEmbeddings

store = PGVectorStore.create_sync(  # same mapping as get_store(), test database
    engine=PGEngine.from_connection_string(
        url="postgresql+psycopg://postgres:postgres@localhost:5432/c31"
    ),
    embedding_service=HashingEmbeddings(),
    table_name="chunks",
    id_column="id",
    content_column="content",
    embedding_column="embedding",
    metadata_columns=["document_id", "owner_id", "chunk_index"],
    metadata_json_column="metadata",
)
question = "A key was exposed in a public repository. How fast must it be rotated?"
for owner in (1, 2):
    print(f"owner {owner}:")
    for doc in owner_retriever(store, owner, k=3).invoke(question):
        m = doc.metadata
        print(f"  doc {m['document_id']} chunk {m['chunk_index']}: {m['source']}")
