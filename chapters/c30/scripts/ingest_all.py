"""Index the Pulse Labs docs (owner 1) and one private HR file (owner 2)."""

import logging
from pathlib import Path

from services.atlas_ai.db import connect
from services.atlas_ai.rag.ingest import ingest_document
from tests.fakes import HashingEmbeddings

logging.basicConfig(level=logging.WARNING)
DOCS = sorted(Path("data/docs").glob("*.md"))
JOBS = [(i, p, 1) for i, p in enumerate(DOCS, start=1)]
JOBS.append((len(DOCS) + 1, Path("data/private/hr-compensation-notes.md"), 2))

embeddings = HashingEmbeddings()
with connect("postgresql://postgres:postgres@localhost:5432/c30") as conn:
    for document_id, path, owner_id in JOBS:
        result = ingest_document(
            document_id, path, owner_id, conn=conn, embeddings=embeddings
        )
        print(
            f"{document_id:>2} owner={owner_id} {path.name:<36} "
            f"{result.status:<9} {result.chunks:>2} chunks"
        )
