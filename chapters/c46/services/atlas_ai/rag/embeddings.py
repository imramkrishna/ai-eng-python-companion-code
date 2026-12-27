"""A deterministic, offline embedding model for tests and local development."""

import numpy as np
from langchain_core.embeddings import Embeddings
from sklearn.feature_extraction.text import HashingVectorizer


class HashingEmbeddings(Embeddings):
    """Hash words and word pairs into a fixed-size, L2-normalized vector.

    Lexical, not semantic: it matches shared words, not shared meaning.
    Use it where a real model is unavailable (CI, offline demos).
    """

    def __init__(self, dimensions: int = 1536) -> None:
        self.dimensions = dimensions
        self._vectorizer = HashingVectorizer(
            n_features=dimensions,
            ngram_range=(1, 2),
            stop_words="english",
            alternate_sign=False,
            norm="l2",
        )

    def _embed(self, texts: list[str]) -> list[list[float]]:
        matrix = self._vectorizer.transform(texts).toarray().astype(np.float32)
        return matrix.tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text])[0]
