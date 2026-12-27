"""Retrieval metrics against a labeled question set."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from services.atlas_ai.rag.search import Hit


@dataclass(frozen=True)
class Case:
    question: str
    expected_docs: set[str]
    must_include: list[str]

    def is_relevant(self, hit: Hit) -> bool:
        """A hit counts if it comes from an expected doc and holds a key fact."""
        text = hit.content.lower()
        return hit.source in self.expected_docs and any(
            fact.lower() in text for fact in self.must_include
        )


def load_cases(path: Path) -> list[Case]:
    cases = []
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["type"] == "unanswerable":
            continue  # nothing to retrieve; tested at the answer level (Ch 35)
        docs = row["expected_doc"]
        docs = {docs} if isinstance(docs, str) else set(docs)
        cases.append(Case(row["question"], docs, row["must_include"]))
    return cases


def first_relevant_rank(case: Case, hits: list[Hit]) -> int | None:
    for rank, hit in enumerate(hits, start=1):
        if case.is_relevant(hit):
            return rank
    return None


def evaluate(
    cases: list[Case], search: Callable[[str], list[Hit]], ks: tuple[int, ...] = (1, 5)
) -> dict[str, float]:
    ranks = [first_relevant_rank(case, search(case.question)) for case in cases]
    metrics = {
        f"hit@{k}": sum(r is not None and r <= k for r in ranks) / len(ranks)
        for k in ks
    }
    metrics["mrr"] = sum(1 / r for r in ranks if r is not None) / len(ranks)
    return metrics
