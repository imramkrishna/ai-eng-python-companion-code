"""Fit instructions, documents and history into a token budget."""

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache


@cache
def _encoding():
    try:
        import tiktoken

        return tiktoken.get_encoding("o200k_base")  # downloads once, then cached
    except Exception:  # no tiktoken, or no network to fetch the encoding file
        return None


def count_tokens(text: str) -> int:
    """Exact for OpenAI's o200k models when tiktoken works; else about 4 chars/token."""
    enc = _encoding()
    if enc is not None:
        return len(enc.encode(text))
    return math.ceil(len(text) / 4)


@dataclass(frozen=True)
class Doc:
    source: str
    text: str
    score: float  # retrieval score, higher is better


@dataclass(frozen=True)
class Turn:
    role: str  # "user" or "assistant"
    content: str


@dataclass
class ContextPlan:
    system: str
    docs: list[Doc] = field(default_factory=list)
    summary: str | None = None
    history: list[Turn] = field(default_factory=list)
    question: str = ""
    dropped: list[str] = field(default_factory=list)

    def tokens(self) -> dict[str, int]:
        return {
            "system": count_tokens(self.system),
            "docs": sum(count_tokens(d.text) for d in self.docs),
            "summary": count_tokens(self.summary or ""),
            "history": sum(count_tokens(t.content) for t in self.history),
            "question": count_tokens(self.question),
        }


def order_for_recall(docs: list[Doc]) -> list[Doc]:
    """Best documents at the edges, weakest in the middle (lost in the middle)."""
    ranked = sorted(docs, key=lambda d: d.score, reverse=True)
    front, back = ranked[0::2], ranked[1::2]
    return front + back[::-1]


def build_context(
    system: str,
    question: str,
    docs: list[Doc],
    history: list[Turn],
    budget: int,
    summarize: Callable[[list[Turn]], str],
    keep_turns: int = 4,
) -> ContextPlan:
    plan = ContextPlan(system=system, question=question)
    remaining = budget - count_tokens(system) - count_tokens(question)
    if remaining < 0:
        raise ValueError("system prompt and question alone exceed the budget")

    # 1. Recent turns verbatim; older turns collapse into one summary.
    old, recent = history[:-keep_turns], history[-keep_turns:]
    if old:
        plan.summary = summarize(old)
        remaining -= count_tokens(plan.summary)
        plan.dropped.append(f"{len(old)} old turns -> summary")
    plan.history = recent
    remaining -= sum(count_tokens(t.content) for t in recent)

    # 2. Documents in score order until the budget runs out.
    for doc in sorted(docs, key=lambda d: d.score, reverse=True):
        cost = count_tokens(doc.text)
        if cost <= remaining:
            plan.docs.append(doc)
            remaining -= cost
        else:
            plan.dropped.append(f"doc {doc.source} ({cost} tokens)")
    plan.docs = order_for_recall(plan.docs)
    return plan
