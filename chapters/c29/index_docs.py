"""Index every Pulse Labs doc for owner 1 using markdown-aware chunks."""

from pathlib import Path

from services.atlas_ai.rag.chunking import markdown_chunks
from services.atlas_ai.rag.embeddings import HashingEmbeddings
from services.atlas_ai.rag.store import connect, index_document

DSN = "postgresql://postgres:postgres@localhost:5432/c29"

with connect(DSN) as conn:
    embeddings = HashingEmbeddings()
    for document_id, path in enumerate(sorted(Path("data/docs").glob("*.md")), 1):
        n = index_document(
            conn,
            document_id=document_id,
            owner_id=1,
            path=path,
            chunker=markdown_chunks,
            embeddings=embeddings,
        )
        print(f"{document_id}  {path.name:<38}{n:>3} chunks")
    total = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
    print(f"total rows in chunks: {total}")
