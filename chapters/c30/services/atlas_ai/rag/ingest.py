"""Ingestion: file -> chunks -> embeddings -> rows in the chunks table."""

import hashlib
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np
import psycopg
from langchain_core.embeddings import Embeddings
from psycopg.types.json import Jsonb

from ..db import connect
from ..llm import get_embeddings

log = logging.getLogger(__name__)
MAX_CHARS = 1_500  # about 350 tokens of English prose
# Bump when chunking or the embedding model changes: every document re-indexes.
INDEX_VERSION = "md-headings-1500/v2"
FENCE = "`" * 3  # a Markdown code fence; code blocks never contain headings


@dataclass(frozen=True)
class Chunk:
    index: int
    content: str
    section: str


@dataclass(frozen=True)
class IngestResult:
    document_id: int
    chunks: int
    status: Literal["ingested", "unchanged"]


def split_markdown(text: str, max_chars: int = MAX_CHARS) -> list[Chunk]:
    """Split on ##/### headings, then pack paragraphs into chunks under max_chars.

    Each chunk starts with a breadcrumb ("Doc title > Section") so it still
    makes sense when retrieved on its own.
    """
    title_match = re.search(r"^# (.+)$", text, flags=re.MULTILINE)
    title = title_match.group(1).strip() if title_match else "Untitled"
    sections: list[tuple[str, list[str]]] = [("Overview", [])]
    in_fence = False
    for line in text.splitlines():
        if line.startswith(FENCE):
            in_fence = not in_fence
        heading = re.match(r"^(##|###) (.+)$", line)
        if heading and not in_fence:
            sections.append((heading.group(2).strip(), []))
        elif in_fence or not line.startswith("# "):  # skip the title line
            sections[-1][1].append(line)

    chunks: list[Chunk] = []
    for section, lines in sections:
        header = f"{title} > {section}\n\n"
        paragraphs = [p.strip() for p in "\n".join(lines).split("\n\n") if p.strip()]
        buffer = ""
        for paragraph in paragraphs:
            if buffer and len(buffer) + len(paragraph) > max_chars:
                chunks.append(Chunk(len(chunks), header + buffer, section))
                buffer = ""
            buffer = f"{buffer}\n\n{paragraph}" if buffer else paragraph
        if buffer:
            chunks.append(Chunk(len(chunks), header + buffer, section))
    return chunks


UPSERT = """
INSERT INTO chunks (document_id, owner_id, chunk_index, content, metadata, embedding)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (document_id, chunk_index) DO UPDATE
SET owner_id = EXCLUDED.owner_id, content = EXCLUDED.content,
    metadata = EXCLUDED.metadata, embedding = EXCLUDED.embedding
"""


def ingest_document(
    document_id: int,
    path: str | Path,
    owner_id: int,
    *,
    conn: psycopg.Connection | None = None,
    embeddings: Embeddings | None = None,
    force: bool = False,
) -> IngestResult:
    """Idempotently (re)index one document. Safe to retry and to rerun."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    digest = hashlib.sha256(f"{INDEX_VERSION}\n{text}".encode()).hexdigest()
    own_conn = conn is None
    conn = conn or connect()
    try:
        row = conn.execute(
            "SELECT metadata->>'sha256', count(*) OVER () FROM chunks "
            "WHERE document_id = %s LIMIT 1",
            (document_id,),
        ).fetchone()
        conn.commit()  # end the read-only transaction before the slow part
        if row and row[0] == digest and not force:
            log.info("document %s unchanged, skipping", document_id)
            return IngestResult(document_id, row[1], "unchanged")

        chunks = split_markdown(text)
        if not chunks:
            raise ValueError(f"{path.name}: no text to index")
        embedder = embeddings or get_embeddings()
        vectors = embedder.embed_documents([c.content for c in chunks])

        rows = [
            (
                document_id,
                owner_id,
                c.index,
                c.content,
                Jsonb({"source": path.name, "section": c.section, "sha256": digest}),
                np.asarray(v, dtype=np.float32),
            )
            for c, v in zip(chunks, vectors, strict=True)
        ]
        # One transaction: readers see the old version or the new one, never half.
        with conn.transaction(), conn.cursor() as cur:
            cur.executemany(UPSERT, rows)
            cur.execute(  # the new version may have fewer chunks than the old
                "DELETE FROM chunks WHERE document_id = %s AND chunk_index >= %s",
                (document_id, len(chunks)),
            )
        log.info("document %s: %d chunks indexed", document_id, len(chunks))
        return IngestResult(document_id, len(chunks), "ingested")
    finally:
        if own_conn:
            conn.close()
