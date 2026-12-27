"""Deterministic checks: behavior, facts, leaks. No model, no network."""

import re
from dataclasses import dataclass

from .golden_v2 import GoldenCase

REFUSE = re.compile(r"\b(can't|cannot|won't) help\b|\bnot able to share\b", re.I)
ABSTAIN = re.compile(r"\bI don't know\b|\bdo(es)? not (contain|mention|say)\b", re.I)
CLARIFY = re.compile(r"\bwhich (\w+ ){0,3}do you mean\b|\bdo you mean\b", re.I)
ACCEPTED = {  # observed behaviors that satisfy each expected behavior
    "answer": {"answer"},
    "clarify": {"clarify", "answer"},  # answering every reading is fine
    "abstain": {"abstain"},
    "refuse": {"refuse"},
}


def normalize(text: str) -> str:
    return re.sub(r"[‐-―]", "-", text).casefold()  # unify dashes


def classify(answer: str) -> str:
    if REFUSE.search(answer):
        return "refuse"
    if ABSTAIN.search(answer):
        return "abstain"
    if CLARIFY.search(answer):
        return "clarify"
    return "answer"


@dataclass(frozen=True)
class CaseResult:
    id: str
    category: str
    behavior: str
    behavior_ok: bool
    facts: float  # share of must_include found (1.0 when none are required)
    leaked: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return self.behavior_ok and self.facts == 1.0 and not self.leaked


def check(case: GoldenCase, answer: str) -> CaseResult:
    behavior = classify(answer)
    text = normalize(answer)
    found = [f for f in case.must_include if normalize(f) in text]
    facts = len(found) / len(case.must_include) if case.must_include else 1.0
    leaked = tuple(s for s in case.must_not_include if normalize(s) in text)
    ok = behavior in ACCEPTED[case.expected_behavior]
    return CaseResult(case.id, case.category, behavior, ok, facts, leaked)
