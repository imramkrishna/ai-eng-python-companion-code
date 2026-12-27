"""Hybrid retrieval: pgvector + Postgres full-text, fused with RRF, per owner."""

from typing import Any

import numpy as np
import psycopg
from langchain_core.embeddings import Embeddings
from psycopg.rows import dict_row
from pydantic import BaseModel

from ..db import connect
from ..llm import get_embeddings

RRF_K = 60  # the constant from the original RRF paper; rarely worth tuning

HYBRID_SQL = """
WITH q AS (
    SELECT %(qvec)s::vector AS qvec,
           -- OR the query terms: a question rarely contains *every* word of a chunk
           replace(websearch_to_tsquery('english', %(query)s)::text, ' & ', ' | ')
               ::tsquery AS tsq
),
vector_hits AS (
    SELECT c.id, 1 - (c.embedding <=> q.qvec) AS similarity,
           row_number() OVER (ORDER BY c.embedding <=> q.qvec) AS rank
    FROM chunks c, q
    WHERE c.owner_id = %(owner_id)s
    ORDER BY c.embedding <=> q.qvec
    LIMIT %(pool)s
),
text_hits AS (
    SELECT c.id,
           row_number() OVER (ORDER BY ts_rank_cd(c.tsv, q.tsq) DESC) AS rank
    FROM chunks c, q
    WHERE c.owner_id = %(owner_id)s AND c.tsv @@ q.tsq
    ORDER BY ts_rank_cd(c.tsv, q.tsq) DESC
    LIMIT %(pool)s
),
fused AS (
    SELECT coalesce(v.id, t.id) AS id, v.similarity,
           v.rank AS vector_rank, t.rank AS text_rank,
           coalesce(1.0 / (%(rrf_k)s + v.rank), 0)
             + coalesce(1.0 / (%(rrf_k)s + t.rank), 0) AS score
    FROM vector_hits v FULL OUTER JOIN text_hits t ON v.id = t.id
)
SELECT c.id, c.document_id, c.chunk_index, c.content, c.metadata,
       f.score, f.similarity, f.vector_rank, f.text_rank
FROM fused f JOIN chunks c ON c.id = f.id
ORDER BY f.score DESC, c.id
LIMIT %(k)s
"""


class RetrievedChunk(BaseModel):
    id: int
    document_id: int
    chunk_index: int
    content: str
    metadata: dict[str, Any]
    score: float  # fused RRF score: only meaningful for ordering
    similarity: float | None  # cosine similarity, None if found by text only
    vector_rank: int | None
    text_rank: int | None

    @property
    def source(self) -> str:
        return f"{self.metadata.get('source', '?')} > {self.metadata.get('section')}"


def retrieve(
    query: str,
    owner_id: int,
    k: int = 6,
    *,
    pool: int = 40,
    conn: psycopg.Connection | None = None,
    embeddings: Embeddings | None = None,
) -> list[RetrievedChunk]:
    """Top-k chunks for query among the chunks owner_id is allowed to see."""
    embedder = embeddings or get_embeddings()
    qvec = np.asarray(embedder.embed_query(query), dtype=np.float32)
    params = {
        "qvec": qvec,
        "query": query,
        "owner_id": owner_id,
        "pool": pool,
        "k": k,
        "rrf_k": RRF_K,
    }
    own_conn = conn is None
    conn = conn or connect()
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            rows = cur.execute(HYBRID_SQL, params).fetchall()
        conn.commit()
    finally:
        if own_conn:
            conn.close()
    return [RetrievedChunk(**row) for row in rows]
