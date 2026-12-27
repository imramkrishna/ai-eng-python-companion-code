"""Combine ranked lists from several retrievers: RRF and weighted score fusion."""

from collections import defaultdict
from collections.abc import Hashable, Mapping, Sequence
from typing import Literal

import numpy as np

Scored = Sequence[tuple[Hashable, float]]  # (item id, score), best first
Norm = Literal["none", "minmax", "zscore"]


def rrf(
    rankings: Mapping[str, Sequence[Hashable]],
    k: int = 60,
    weights: Mapping[str, float] | None = None,
) -> list[tuple[Hashable, float]]:
    """Reciprocal Rank Fusion: sum of w / (k + rank) over the lists an item is in."""
    fused: dict[Hashable, float] = defaultdict(float)
    for name, ranking in rankings.items():
        w = 1.0 if weights is None else weights.get(name, 0.0)
        for rank, item in enumerate(ranking, start=1):
            fused[item] += w / (k + rank)
    return sorted(fused.items(), key=lambda kv: -kv[1])


def normalize(scores: np.ndarray, method: Norm) -> np.ndarray:
    """Put one retriever's scores on a comparable scale (per query)."""
    if method == "none" or len(scores) == 0:
        return scores
    if method == "minmax":
        span = scores.max() - scores.min()
        return (scores - scores.min()) / span if span > 0 else np.ones_like(scores)
    std = scores.std()
    return (scores - scores.mean()) / std if std > 0 else np.zeros_like(scores)


def weighted_fusion(
    results: Mapping[str, Scored],
    weights: Mapping[str, float],
    norm: Norm = "minmax",
) -> list[tuple[Hashable, float]]:
    """Convex combination of normalized scores; missing items get the list's floor."""
    per_list: dict[str, dict[Hashable, float]] = {}
    for name, scored in results.items():
        values = normalize(np.array([s for _, s in scored], dtype=float), norm)
        per_list[name] = {item: float(v) for (item, _), v in zip(scored, values)}
    items = {item for scored in per_list.values() for item in scored}
    fused = {}
    for item in items:
        total = 0.0
        for name, scores in per_list.items():
            floor = min(scores.values(), default=0.0)  # "not retrieved" = worst seen
            total += weights.get(name, 0.0) * scores.get(item, floor)
        fused[item] = total
    return sorted(fused.items(), key=lambda kv: -kv[1])
