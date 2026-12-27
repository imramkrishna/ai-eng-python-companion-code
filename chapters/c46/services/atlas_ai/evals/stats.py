"""Uncertainty for eval scores: bootstrap intervals and paired comparisons."""

from dataclasses import dataclass

import numpy as np
from scipy.stats import binomtest


@dataclass(frozen=True)
class Interval:
    mean: float
    low: float
    high: float

    def __str__(self) -> str:
        return f"{self.mean:.3f} [{self.low:.3f}, {self.high:.3f}]"


def bootstrap_ci(
    scores: np.ndarray, n_boot: int = 10_000, level: float = 0.95, seed: int = 35
) -> Interval:
    """Percentile bootstrap CI of the mean of per-question scores."""
    rng = np.random.default_rng(seed)
    scores = np.asarray(scores, dtype=float)
    idx = rng.integers(0, len(scores), size=(n_boot, len(scores)))
    means = scores[idx].mean(axis=1)
    alpha = (1 - level) / 2
    low, high = np.quantile(means, [alpha, 1 - alpha])
    return Interval(scores.mean(), low, high)


def paired_bootstrap_diff(
    a: np.ndarray, b: np.ndarray, n_boot: int = 10_000, seed: int = 35
) -> Interval:
    """CI for mean(b - a), resampling questions so the pairing is kept."""
    return bootstrap_ci(np.asarray(b) - np.asarray(a), n_boot=n_boot, seed=seed)


def mcnemar_exact(a_pass: np.ndarray, b_pass: np.ndarray) -> tuple[int, int, float]:
    """Exact McNemar test on pass/fail per question. Returns (b_only, a_only, p)."""
    a_pass, b_pass = np.asarray(a_pass, bool), np.asarray(b_pass, bool)
    b_only = int(np.sum(b_pass & ~a_pass))  # fixed by B
    a_only = int(np.sum(a_pass & ~b_pass))  # broken by B
    if b_only + a_only == 0:
        return 0, 0, 1.0
    p = binomtest(b_only, b_only + a_only, 0.5).pvalue
    return b_only, a_only, float(p)
