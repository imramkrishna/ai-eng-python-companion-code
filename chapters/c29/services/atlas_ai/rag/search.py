"""Vector, keyword and hybrid (RRF) search over the `chunks` table."""

from dataclasses import dataclass

import numpy as np
import psycopg
from langchain_core.embeddings import Embeddings


@dataclass(frozen=True)
class Hit:
    chunk_id: int
    source: str
    content: str
    score: float


VECTOR_SQL = """
SELECT id, metadata->>'source', content, 1 - (embedding <=> %(q)s) AS score
FROM chunks
WHERE owner_id = %(owner)s
ORDER BY embedding <=> %(q)s
LIMIT %(k)s
"""

# websearch_to_tsquery ANDs every term; questions match better with OR.
ANY_TERM = "replace(websearch_to_tsquery('english', %(text)s)::text, ' & ', ' | ')"

KEYWORD_SQL = f"""
SELECT id, metadata->>'source', content, ts_rank(tsv, query) AS score
FROM chunks, CAST({ANY_TERM} AS tsquery) AS query
WHERE owner_id = %(owner)s AND tsv @@ query
ORDER BY score DESC
LIMIT %(k)s
"""

HYBRID_SQL = f"""
WITH vector AS (
    SELECT id, row_number() OVER (ORDER BY embedding <=> %(q)s) AS rank
    FROM chunks
    WHERE owner_id = %(owner)s
    ORDER BY embedding <=> %(q)s
    LIMIT %(pool)s
),
keyword AS (
    SELECT id, row_number() OVER (ORDER BY ts_rank(tsv, query) DESC) AS rank
    FROM chunks, CAST({ANY_TERM} AS tsquery) AS query
    WHERE owner_id = %(owner)s AND tsv @@ query
    ORDER BY rank
    LIMIT %(pool)s
),
fused AS (
    SELECT id, sum(1.0 / (%(rrf_k)s + rank)) AS score
    FROM (SELECT * FROM vector UNION ALL SELECT * FROM keyword) AS both_lists
    GROUP BY id
)
SELECT c.id, c.metadata->>'source', c.content, f.score
FROM fused AS f JOIN chunks AS c USING (id)
ORDER BY f.score DESC
LIMIT %(k)s
"""


class ChunkSearch:
    def __init__(self, conn: psycopg.Connection, embeddings: Embeddings) -> None:
        self.conn = conn
        self.embeddings = embeddings

    def _run(self, sql: str, params: dict) -> list[Hit]:
        return [Hit(*row) for row in self.conn.execute(sql, params).fetchall()]

    def _vec(self, text: str) -> np.ndarray:
        return np.asarray(self.embeddings.embed_query(text), dtype=np.float32)

    def vector(self, text: str, owner_id: int, k: int = 6) -> list[Hit]:
        return self._run(VECTOR_SQL, {"q": self._vec(text), "owner": owner_id, "k": k})

    def keyword(self, text: str, owner_id: int, k: int = 6) -> list[Hit]:
        return self._run(KEYWORD_SQL, {"text": text, "owner": owner_id, "k": k})

    def hybrid(
        self, text: str, owner_id: int, k: int = 6, pool: int = 40, rrf_k: int = 60
    ) -> list[Hit]:
        params = {
            "q": self._vec(text),
            "text": text,
            "owner": owner_id,
            "k": k,
            "pool": pool,
            "rrf_k": rrf_k,
        }
        return self._run(HYBRID_SQL, params)
