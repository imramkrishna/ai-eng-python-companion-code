"""Offline evaluation of triage decisions against a labeled PR set."""

import asyncio
import json
from dataclasses import dataclass
from pathlib import Path

from sklearn.metrics import classification_report, confusion_matrix

from prtriage.classify import Classifier, enforce_policy
from prtriage.policy import compute_signals

CATEGORIES = ["bug", "feature", "docs", "risky"]


@dataclass
class EvalReport:
    ids: list[str]
    expected: list[str]
    predicted: list[str]

    @property
    def accuracy(self) -> float:
        hits = sum(e == p for e, p in zip(self.expected, self.predicted))
        return hits / len(self.expected)

    @property
    def risky_recall(self) -> float:
        risky = [p for e, p in zip(self.expected, self.predicted) if e == "risky"]
        return sum(p == "risky" for p in risky) / len(risky)

    def errors(self) -> list[tuple[str, str, str]]:
        triples = zip(self.ids, self.expected, self.predicted)
        return [(i, e, p) for i, e, p in triples if e != p]

    def table(self) -> str:
        return classification_report(
            self.expected,
            self.predicted,
            labels=CATEGORIES,
            digits=2,
            zero_division=0,
        )

    def matrix(self):
        return confusion_matrix(self.expected, self.predicted, labels=CATEGORIES)


def load_cases(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line]


def to_diff(case: dict) -> dict:
    files = [{"patch": "", **f} for f in case["files"]]
    return {
        "title": case["title"],
        "body": case["body"],
        "author": case["author"],
        "files": files,
        "total_additions": sum(f["additions"] for f in files),
        "total_deletions": sum(f["deletions"] for f in files),
    }


async def evaluate(classifier: Classifier, cases: list[dict]) -> EvalReport:
    async def one(case: dict) -> str:
        diff = to_diff(case)
        signals = compute_signals(diff, {"state": case["ci"]})
        result = enforce_policy(await classifier.classify(diff, signals), signals)
        return result.category

    predicted = await asyncio.gather(*(one(c) for c in cases))
    return EvalReport(
        [c["id"] for c in cases], [c["expected"] for c in cases], list(predicted)
    )
