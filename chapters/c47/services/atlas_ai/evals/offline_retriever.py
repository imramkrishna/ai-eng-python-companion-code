"""A small BM25 retriever over the Pulse Labs docs, for offline evals."""

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

TOKEN = re.compile(r"[a-z0-9_.]+")


def tokenize(text: str) -> list[str]:
    return [t.strip(".") for t in TOKEN.findall(text.lower()) if t.strip(".")]


@dataclass(frozen=True)
class Chunk:
    doc: str  # file name, e.g. "aqi-guide.md"
    index: int
    heading: str
    text: str


def chunk_markdown(path: Path) -> list[Chunk]:
    """Split a document on its level-2 headings; keep the title in every chunk."""
    raw = path.read_text("utf-8")
    title = raw.splitlines()[0].lstrip("# ").strip()
    sections = re.split(r"(?m)^## ", raw)
    chunks = []
    for i, body in enumerate(sections):
        heading = title if i == 0 else body.splitlines()[0].strip()
        chunks.append(Chunk(path.name, i, heading, f"{title}\n{body}"))
    return chunks


class BM25Retriever:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenize(c.text)) for c in chunks]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.avg_len = sum(self.lengths) / len(self.lengths)
        df = Counter(term for d in self.docs for term in d)
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    @classmethod
    def from_dir(cls, docs_dir: Path, **kwargs: float) -> "BM25Retriever":
        chunks = [c for p in sorted(docs_dir.glob("*.md")) for c in chunk_markdown(p)]
        return cls(chunks, **kwargs)

    def score(self, query: str, i: int) -> float:
        tf, length = self.docs[i], self.lengths[i]
        total = 0.0
        for term in set(tokenize(query)):
            if term not in tf:
                continue
            f = tf[term]
            norm = self.k1 * (1 - self.b + self.b * length / self.avg_len)
            total += self.idf[term] * f * (self.k1 + 1) / (f + norm)
        return total

    def search(self, query: str, k: int = 6) -> list[tuple[Chunk, float]]:
        scored = [(c, self.score(query, i)) for i, c in enumerate(self.chunks)]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return [(c, s) for c, s in scored[:k] if s > 0]

    def search_diverse(
        self, query: str, k: int = 6, max_per_doc: int = 1
    ) -> list[tuple[Chunk, float]]:
        """Like search, but cap how many chunks one document may contribute."""
        picked: list[tuple[Chunk, float]] = []
        per_doc: Counter[str] = Counter()
        for chunk, score in self.search(query, k=len(self.chunks)):
            if per_doc[chunk.doc] < max_per_doc:
                picked.append((chunk, score))
                per_doc[chunk.doc] += 1
            if len(picked) == k:
                break
        return picked
