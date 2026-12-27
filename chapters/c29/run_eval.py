"""Compare chunkers x search modes on the Atlas golden questions."""

from pathlib import Path

from services.atlas_ai.rag.chunking import (
    fixed_size_chunks,
    markdown_chunks,
    recursive_chunks,
    semantic_chunks,
)
from services.atlas_ai.rag.embeddings import HashingEmbeddings
from services.atlas_ai.rag.evaluate import evaluate, load_cases
from services.atlas_ai.rag.search import ChunkSearch
from services.atlas_ai.rag.store import connect, index_document

DSN = "postgresql://postgres:postgres@localhost:5432/c29"
DOCS = sorted(Path("data/docs").glob("*.md"))
embeddings = HashingEmbeddings()
cases = load_cases(Path("data/eval/atlas_golden.jsonl"))
chunkers = {
    "fixed": lambda t: fixed_size_chunks(t, 800, 100),
    "recursive": recursive_chunks,
    "markdown": markdown_chunks,
    "semantic": lambda t: semantic_chunks(t, embeddings),
}

print(f"{len(cases)} answerable questions")
print(f"{'chunker':<10}{'mode':<9}{'hit@1':>7}{'hit@5':>7}{'mrr':>7}")
with connect(DSN) as conn:
    search = ChunkSearch(conn, embeddings)
    for name, chunker in chunkers.items():
        conn.execute("TRUNCATE chunks")
        for doc_id, path in enumerate(DOCS, 1):
            index_document(
                conn,
                document_id=doc_id,
                owner_id=1,
                path=path,
                chunker=chunker,
                embeddings=embeddings,
            )
        for mode in ("vector", "keyword", "hybrid"):
            run = getattr(search, mode)
            m = evaluate(cases, lambda q: run(q, owner_id=1, k=10))
            print(
                f"{name:<10}{mode:<9}{m['hit@1']:>7.2f}{m['hit@5']:>7.2f}"
                f"{m['mrr']:>7.2f}"
            )
