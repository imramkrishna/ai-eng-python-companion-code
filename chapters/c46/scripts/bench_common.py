"""Shared setup for the chapter's experiments: corpus, golden cases, retrievers."""

from collections.abc import Callable
from pathlib import Path

import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from psycopg.types.json import Jsonb

from services.atlas_ai.evals.retrieval_bench import Passage, load_cases, load_corpus
from services.atlas_ai.rag.bm25 import BM25Index
from services.atlas_ai.rag.chunking import Chunk, markdown_chunks
from services.atlas_ai.rag.embeddings import HashingEmbeddings

DSN = "postgresql://postgres:postgres@localhost:5432/c46"
DOCS = Path("data/docs")
CASES = load_cases(Path("data/eval/atlas_golden.jsonl"))
EMBEDDINGS = HashingEmbeddings()


def connect() -> psycopg.Connection:
    conn = psycopg.connect(DSN)
    register_vector(conn)
    return conn


def index_corpus(
    conn: psycopg.Connection, chunker: Callable[[str], list[Chunk]] = markdown_chunks
) -> list[Passage]:
    """(Re)load the chunks table with one chunker's output; ids = passage ids."""
    passages = load_corpus(DOCS, chunker)
    vectors = EMBEDDINGS.embed_documents([p.content for p in passages])
    with conn.transaction():
        conn.execute("TRUNCATE chunks RESTART IDENTITY")
        doc_ids = {
            name: i for i, name in enumerate(sorted({p.source for p in passages}), 1)
        }
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO chunks (id, document_id, owner_id, chunk_index, content,"
                " metadata, embedding) VALUES (%s, %s, 1, %s, %s, %s, %s)",
                [
                    (
                        p.id,
                        doc_ids[p.source],
                        p.id,
                        p.content,
                        Jsonb({"source": p.source}),
                        np.asarray(v, dtype=np.float32),
                    )
                    for p, v in zip(passages, vectors, strict=True)
                ],
            )
    return passages


class Retrievers:
    """BM25 in Python, cosine kNN in pgvector; both return (passage id, score)."""

    def __init__(self, conn: psycopg.Connection, passages: list[Passage]) -> None:
        self.conn, self.passages = conn, passages
        self.bm25 = BM25Index([p.content for p in passages])

    def lexical(self, query: str, n: int = 40) -> list[tuple[int, float]]:
        return self.bm25.search(query, n)

    def vector(self, query: str, n: int = 40) -> list[tuple[int, float]]:
        qvec = np.asarray(EMBEDDINGS.embed_query(query), dtype=np.float32)
        rows = self.conn.execute(
            "SELECT id, 1 - (embedding <=> %s) FROM chunks"
            " WHERE owner_id = 1 ORDER BY embedding <=> %s LIMIT %s",
            (qvec, qvec, n),
        ).fetchall()
        return [(int(i), float(s)) for i, s in rows]

    def as_passages(self, scored) -> list[Passage]:
        return [self.passages[int(i)] for i, _ in scored]
