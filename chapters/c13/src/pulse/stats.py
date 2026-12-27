"""Reusable statistics helpers for Pulse: intervals, comparisons, corrections."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

ArrayLike = Sequence[float] | np.ndarray | pd.Series


@dataclass(frozen=True)
class Interval:
    estimate: float
    low: float
    high: float
    level: float = 0.95


@dataclass(frozen=True)
class Comparison:
    """Everything worth reporting about a two-group comparison."""

    n_a: int
    n_b: int
    mean_diff: float
    diff_ci: Interval
    hedges_g: float
    welch_p: float
    mannwhitney_p: float
    prob_a_greater: float  # P(random a > random b), the common-language effect


def _clean(values: ArrayLike, name: str) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if arr.size < 3:
        raise ValueError(f"{name} needs at least 3 non-missing values, got {arr.size}")
    return arr


def bootstrap_ci(
    values: ArrayLike,
    statistic: Callable[[np.ndarray], float] = np.median,
    level: float = 0.95,
    n_resamples: int = 9_999,
    seed: int | None = 0,
) -> Interval:
    """BCa bootstrap confidence interval for any one-sample statistic."""
    data = _clean(values, "values")
    res = stats.bootstrap(
        (data,),
        statistic,
        confidence_level=level,
        n_resamples=n_resamples,
        method="BCa",
        rng=np.random.default_rng(seed),
    )
    ci = res.confidence_interval
    return Interval(float(statistic(data)), float(ci.low), float(ci.high), level)


def hedges_g(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = len(a), len(b)
    pooled_var = ((na - 1) * a.var(ddof=1) + (nb - 1) * b.var(ddof=1)) / (na + nb - 2)
    correction = 1 - 3 / (4 * (na + nb) - 9)
    return float((a.mean() - b.mean()) / np.sqrt(pooled_var) * correction)


def compare_groups(a: ArrayLike, b: ArrayLike, level: float = 0.95) -> Comparison:
    """Welch t-test + Mann-Whitney U + effect sizes, reported together."""
    x, y = _clean(a, "a"), _clean(b, "b")
    t = stats.ttest_ind(x, y, equal_var=False)
    ci = t.confidence_interval(confidence_level=level)
    u = stats.mannwhitneyu(x, y, alternative="two-sided")
    diff = float(x.mean() - y.mean())
    return Comparison(
        n_a=x.size,
        n_b=y.size,
        mean_diff=diff,
        diff_ci=Interval(diff, float(ci.low), float(ci.high), level),
        hedges_g=hedges_g(x, y),
        welch_p=float(t.pvalue),
        mannwhitney_p=float(u.pvalue),
        prob_a_greater=float(u.statistic / (x.size * y.size)),
    )


def adjust_pvalues(pvalues: ArrayLike, method: str = "holm") -> np.ndarray:
    """Correct a family of p-values ('holm' for FWER, 'fdr_bh' for FDR)."""
    p = np.asarray(pvalues, dtype=float)
    if np.any((p < 0) | (p > 1)):
        raise ValueError("p-values must lie in [0, 1]")
    return multipletests(p, method=method)[1]
