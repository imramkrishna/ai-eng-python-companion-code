"""Write chunks and their embeddings into the pgvector `chunks` table."""

from collections.abc import Callable
from pathlib import Path

import numpy as np
import psycopg
from langchain_core.embeddings import Embeddings
from pgvector.psycopg import register_vector
from psycopg.types.json import Jsonb

from services.atlas_ai.rag.chunking import Chunk

UPSERT = """
INSERT INTO chunks (document_id, owner_id, chunk_index, content, metadata, embedding)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (document_id, chunk_index) DO UPDATE
SET content = EXCLUDED.content,
    metadata = EXCLUDED.metadata,
    embedding = EXCLUDED.embedding
"""


def connect(dsn: str) -> psycopg.Connection:
    conn = psycopg.connect(dsn)
    register_vector(conn)  # teach psycopg to send/receive numpy arrays as vectors
    return conn


def index_document(
    conn: psycopg.Connection,
    *,
    document_id: int,
    owner_id: int,
    path: Path,
    chunker: Callable[[str], list[Chunk]],
    embeddings: Embeddings,
) -> int:
    """Chunk, embed and upsert one document. Returns the number of chunks."""
    chunks = chunker(path.read_text(encoding="utf-8"))
    vectors = embeddings.embed_documents([c.content for c in chunks])
    rows = [
        (
            document_id,
            owner_id,
            c.chunk_index,
            c.content,
            Jsonb({**c.metadata, "source": path.name}),
            np.asarray(v, dtype=np.float32),
        )
        for c, v in zip(chunks, vectors, strict=True)
    ]
    with conn.transaction():
        # Remove stale chunks if the document now has fewer of them.
        conn.execute(
            "DELETE FROM chunks WHERE document_id = %s AND chunk_index >= %s",
            (document_id, len(chunks)),
        )
        with conn.cursor() as cur:
            cur.executemany(UPSERT, rows)
    return len(chunks)
