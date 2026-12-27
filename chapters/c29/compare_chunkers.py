"""Compare chunking strategies on the Pulse Labs docs."""

from pathlib import Path
from statistics import mean, median

from services.atlas_ai.rag.chunking import (
    fixed_size_chunks,
    markdown_chunks,
    recursive_chunks,
    semantic_chunks,
)
from services.atlas_ai.rag.embeddings import HashingEmbeddings

DOCS = sorted(Path("data/docs").glob("*.md"))
embeddings = HashingEmbeddings()
strategies = {
    "fixed(800, 100)": lambda t: fixed_size_chunks(t, 800, 100),
    "recursive(800)": lambda t: recursive_chunks(t, 800),
    "markdown(1200)": lambda t: markdown_chunks(t, 1200),
    "semantic(p20)": lambda t: semantic_chunks(t, embeddings),
}

print(f"{'strategy':<17}{'chunks':>7}{'mean':>7}{'median':>8}{'min':>6}{'max':>6}")
for name, split in strategies.items():
    sizes = [len(c.content) for doc in DOCS for c in split(doc.read_text())]
    print(
        f"{name:<17}{len(sizes):>7}{mean(sizes):>7.0f}{median(sizes):>8.0f}"
        f"{min(sizes):>6}{max(sizes):>6}"
    )
