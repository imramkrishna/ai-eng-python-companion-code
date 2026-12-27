"""A retrieval benchmark: corpus, golden cases, per-question ranks, metrics + CIs."""

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..rag.chunking import Chunk
from .stats import Interval, bootstrap_ci


@dataclass(frozen=True)
class Passage:
    id: int
    source: str  # file name, e.g. "aqi-guide.md"
    content: str


@dataclass(frozen=True)
class Case:
    id: str
    question: str
    expected_docs: frozenset[str]
    must_include: tuple[str, ...]

    def is_relevant(self, p: Passage) -> bool:
        """Relevant = from an expected document AND contains a must-include fact."""
        text = p.content.lower()
        return p.source in self.expected_docs and any(
            fact.lower() in text for fact in self.must_include
        )


SearchFn = Callable[[str], Sequence[Passage]]


def load_corpus(docs_dir: Path, chunker: Callable[[str], list[Chunk]]) -> list[Passage]:
    passages: list[Passage] = []
    for path in sorted(docs_dir.glob("*.md")):
        for chunk in chunker(path.read_text(encoding="utf-8")):
            passages.append(Passage(len(passages), path.name, chunk.content))
    return passages


def load_cases(path: Path) -> list[Case]:
    cases = []
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["type"] == "unanswerable":
            continue  # nothing to retrieve; abstention is an answer-level metric
        docs = row["expected_doc"]
        docs = [docs] if isinstance(docs, str) else docs
        cases.append(
            Case(
                row["id"], row["question"], frozenset(docs), tuple(row["must_include"])
            )
        )
    return cases


def first_relevant_ranks(cases: Sequence[Case], search: SearchFn) -> list[int | None]:
    ranks: list[int | None] = []
    for case in cases:
        hits = search(case.question)
        rank = next((r for r, p in enumerate(hits, 1) if case.is_relevant(p)), None)
        ranks.append(rank)
    return ranks


def per_question(ranks: Sequence[int | None], metric: str) -> np.ndarray:
    """0/1 hit@k or reciprocal rank for each question: the unit to bootstrap."""
    if metric == "mrr":
        return np.array([1 / r if r else 0.0 for r in ranks])
    k = int(metric.removeprefix("hit@"))
    return np.array([1.0 if r and r <= k else 0.0 for r in ranks])


def summarize(
    ranks: Sequence[int | None], metrics: Sequence[str] = ("hit@1", "hit@5", "mrr")
) -> dict[str, Interval]:
    return {m: bootstrap_ci(per_question(ranks, m)) for m in metrics}


def fmt(iv: Interval) -> str:
    """0.74 [0.56,0.89]: mean and 95% CI in a 16-character cell."""
    return f"{iv.mean:.2f} [{iv.low:.2f},{iv.high:.2f}]"
