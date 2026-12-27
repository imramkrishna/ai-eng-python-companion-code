"""A tiny offline embedder: hashed bag of words, good enough to demo search."""

import hashlib
import math
import re

DIMS = 256
STOP = {"the", "a", "an", "and", "or", "to", "of", "in", "on", "for", "is", "me",
        "i", "my", "with", "at", "be", "it", "that", "this", "are", "what", "do"}


def _bucket(word: str) -> int:
    digest = hashlib.blake2b(word.encode(), digest_size=4).digest()
    return int.from_bytes(digest) % DIMS


def embed_one(text: str) -> list[float]:
    vec = [0.0] * DIMS
    for word in re.findall(r"\w+(?:\.\w+)*", text.lower()):
        if word not in STOP:
            vec[_bucket(word.rstrip("s"))] += (
                1.0  # crude stemming: "reports" ~ "report"
            )
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def embed(texts: list[str]) -> list[list[float]]:
    """Matches LangGraph's EmbeddingsFunc: a batch of texts in, vectors out."""
    return [embed_one(t) for t in texts]
