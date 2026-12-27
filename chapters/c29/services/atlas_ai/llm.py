"""Model factories for the Atlas AI service (embedding part)."""

import os

from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings

from services.atlas_ai.rag.embeddings import HashingEmbeddings

EMBEDDING_DIMENSIONS = 1536  # must match the vector(1536) column


def get_embeddings(model: str | None = None) -> Embeddings:
    """Return the configured embedding model.

    `ATLAS_EMBEDDING_MODEL` is "provider:model", e.g.
    "openai:text-embedding-3-small", or "local:hashing" for offline work.
    """
    model = model or os.environ.get(
        "ATLAS_EMBEDDING_MODEL", "openai:text-embedding-3-small"
    )
    if model == "local:hashing":
        return HashingEmbeddings(dimensions=EMBEDDING_DIMENSIONS)
    return init_embeddings(model, dimensions=EMBEDDING_DIMENSIONS)
