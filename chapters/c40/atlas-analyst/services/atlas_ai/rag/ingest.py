"""Skeleton ingestion: split markdown by headings, index for full-text search.

Chapter 30's version adds embeddings and change detection; the table is the same.
"""

import re
from pathlib import Path

from psycopg.types.json import Jsonb

from ..db import connect

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS chunks (
    id bigserial PRIMARY KEY,
    document_id int NOT NULL,
    owner_id int NOT NULL,
    chunk_index int NOT NULL,
    content text NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}',
    embedding vector(1536),  -- NULL in the skeleton; Milestone 2 fills it
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    UNIQUE (document_id, chunk_index)
);
CREATE INDEX IF NOT EXISTS chunks_tsv ON chunks USING gin (tsv);
CREATE INDEX IF NOT EXISTS chunks_owner ON chunks (owner_id);
"""


def split_sections(text: str) -> list[tuple[str, str]]:
    """Return (heading, body) pairs for every `##` section."""
    parts = re.split(r"^## +(.+)$", text, flags=re.M)
    return [(h.strip(), b.strip()) for h, b in zip(parts[1::2], parts[2::2])]


def ingest_document(document_id: int, path: Path, owner_id: int) -> int:
    sections = split_sections(Path(path).read_text(encoding="utf-8"))
    with connect() as conn:
        conn.execute(SCHEMA)
        conn.execute("DELETE FROM chunks WHERE document_id = %s", (document_id,))
        for i, (heading, body) in enumerate(sections):
            # Keep the heading in the text: it is often the best search match.
            content = f"{heading}\n\n{body}"
            meta = Jsonb({"source": Path(path).name, "section": heading})
            conn.execute(
                "INSERT INTO chunks (document_id, owner_id, chunk_index, content,"
                " metadata) VALUES (%s, %s, %s, %s, %s)",
                (document_id, owner_id, i, content, meta),
            )
    return len(sections)
