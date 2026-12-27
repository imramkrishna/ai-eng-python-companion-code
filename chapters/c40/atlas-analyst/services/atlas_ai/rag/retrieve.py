"""Skeleton retrieval: full-text only, always filtered by owner.

Chapter 30's hybrid pgvector + full-text RRF version keeps this signature.
"""

from pydantic import BaseModel

from ..db import connect

SEARCH_SQL = """
SELECT document_id, chunk_index, content, metadata->>'source' AS source,
       metadata->>'section' AS section
FROM chunks,
     -- OR the terms: a question rarely contains every word of a chunk
     to_tsquery('english', replace(
         websearch_to_tsquery('english', %(query)s)::text, ' & ', ' | ')) AS q
WHERE owner_id = %(owner_id)s AND tsv @@ q
ORDER BY ts_rank_cd(tsv, q) DESC
LIMIT %(k)s
"""


class RetrievedChunk(BaseModel):
    document_id: int
    chunk_index: int
    content: str
    source: str
    section: str


def retrieve(query: str, owner_id: int, k: int = 6) -> list[RetrievedChunk]:
    params = {"query": query, "owner_id": owner_id, "k": k}
    with connect() as conn:
        rows = conn.execute(SEARCH_SQL, params).fetchall()
    return [
        RetrievedChunk(
            document_id=r[0], chunk_index=r[1], content=r[2], source=r[3], section=r[4]
        )
        for r in rows
    ]
