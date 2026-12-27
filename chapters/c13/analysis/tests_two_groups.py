"""Two-group comparisons: Welch's t-test, effect size, Mann-Whitney U."""

import numpy as np
from scipy import stats

from analysis.data import load_daily

ktm = load_daily().query("city == 'Kathmandu'")


def hedges_g(a: np.ndarray, b: np.ndarray) -> float:
    """Standardized mean difference with a small-sample correction."""
    na, nb = len(a), len(b)
    pooled = np.sqrt(
        ((na - 1) * a.var(ddof=1) + (nb - 1) * b.var(ddof=1)) / (na + nb - 2)
    )
    return (a.mean() - b.mean()) / pooled * (1 - 3 / (4 * (na + nb) - 9))


def compare(label: str, a: np.ndarray, b: np.ndarray) -> None:
    t = stats.ttest_ind(a, b, equal_var=False)  # Welch: no equal-variance assumption
    ci = t.confidence_interval(confidence_level=0.95)
    u = stats.mannwhitneyu(a, b, alternative="two-sided")
    print(
        f"{label}: n={len(a)}/{len(b)}  means {a.mean():.1f} vs {b.mean():.1f}"
        f"  medians {np.median(a):.1f} vs {np.median(b):.1f}"
    )
    print(
        f"  Welch t={t.statistic:.2f} df={t.df:.1f} p={t.pvalue:.3g}"
        f"  diff 95% CI [{ci.low:.1f}, {ci.high:.1f}]  g={hedges_g(a, b):.2f}"
    )
    print(
        f"  Mann-Whitney U={u.statistic:.0f} p={u.pvalue:.3g}"
        f"  P(A>B)={u.statistic / (len(a) * len(b)):.2f}"
    )


def season(name: str) -> np.ndarray:
    return ktm.loc[ktm["season"] == name, "pm2_5"].to_numpy()


compare("winter vs monsoon", season("winter"), season("monsoon"))
compare("pre- vs post-monsoon", season("pre-monsoon"), season("post-monsoon"))
