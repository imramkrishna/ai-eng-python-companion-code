"""Pairwise comparison with an order swap to cancel position bias."""

from collections.abc import Callable
from typing import Literal

Choice = Literal["A", "B", "tie"]
# (question, first answer shown, second answer shown) -> "A" | "B" | "tie"
PairJudge = Callable[[str, str, str], Choice]


def compare(judge: PairJudge, question: str, old: str, new: str) -> str:
    """Ask twice with the order swapped; only a consistent preference counts."""
    first = judge(question, old, new)  # old shown as A
    second = judge(question, new, old)  # new shown as A
    if first == "B" and second == "A":
        return "new"
    if first == "A" and second == "B":
        return "old"
    return "tie"  # disagreement between orders is position bias, not quality
