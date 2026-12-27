from services.atlas_ai.rag.embeddings import HashingEmbeddings
from services.atlas_ai.rag.search import ChunkSearch
from services.atlas_ai.rag.store import connect

conn = connect("postgresql://postgres:postgres@localhost:5432/c29")
search = ChunkSearch(conn, HashingEmbeddings())
question = "How much is the on-call stipend per week?"
for mode in ("vector", "keyword", "hybrid"):
    print(f"-- {mode}")
    for hit in getattr(search, mode)(question, owner_id=1, k=3):
        heading = hit.content.splitlines()[0][:52]
        print(f"{hit.score:.4f}  {hit.source:<26} {heading}")
