"""A small in-memory index over the Pulse Labs docs: BM25 plus hashed vectors."""

import math
import re
import zlib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

TOKEN = re.compile(r"[a-z0-9_.]+")
STOP = set(
    "a an and are at be by can do does for how i in is it of on or the to what when"
    " which who why with".split()
)


def terms(text: str) -> list[str]:
    return [t.strip(".") for t in TOKEN.findall(text.lower()) if t not in STOP]


def count_tokens(text: str) -> int:
    """Rough estimate (about 4 characters per token for English prose)."""
    return max(1, math.ceil(len(text) / 4))


@dataclass(frozen=True)
class Chunk:
    id: str
    doc: str
    content: str


def load_chunks(docs_dir: Path, max_words: int = 120) -> list[Chunk]:
    """Split each document at ## headings, then into windows of max_words."""
    chunks: list[Chunk] = []
    for path in sorted(docs_dir.glob("*.md")):
        for section in re.split(r"\n(?=## )", path.read_text(encoding="utf-8")):
            words = section.split()
            for start in range(0, len(words), max_words):
                text = " ".join(words[start : start + max_words])
                chunks.append(Chunk(f"{path.stem}#{len(chunks)}", path.name, text))
    return chunks


class Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.2, b: float = 0.75) -> None:
        self.chunks = chunks
        self.k1, self.b = k1, b
        self.tf = [Counter(terms(c.content)) for c in chunks]
        self.lengths = [sum(tf.values()) for tf in self.tf]
        self.avg_len = sum(self.lengths) / len(self.lengths)
        df = Counter(t for tf in self.tf for t in tf)
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self.vectors = [self._embed_terms(tf) for tf in self.tf]

    def bm25(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        q = terms(query)
        scored = []
        for chunk, tf, length in zip(self.chunks, self.tf, self.lengths):
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    norm = self.k1 * (1 - self.b + self.b * length / self.avg_len)
                    s += self.idf[t] * f * (self.k1 + 1) / (f + norm)
            scored.append((chunk, s))
        return sorted(scored, key=lambda p: p[1], reverse=True)[:k]

    def _embed_terms(self, tf: Counter[str], dims: int = 256) -> list[float]:
        vec = [0.0] * dims
        for t, f in tf.items():
            vec[zlib.crc32(t.encode()) % dims] += f * self.idf.get(t, 1.0)
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed(self, text: str) -> list[float]:
        """Stand-in for an embedding model: a hashed, IDF-weighted bag of words."""
        return self._embed_terms(Counter(terms(text)))

    def vector(self, qvec: list[float], k: int) -> list[tuple[Chunk, float]]:
        scored = [
            (c, sum(a * b for a, b in zip(qvec, v)))
            for c, v in zip(self.chunks, self.vectors)
        ]
        return sorted(scored, key=lambda p: p[1], reverse=True)[:k]
