"""Paired comparison of chunk sizes under the fixed context budget."""

import numpy as np
import pandas as pd
from scipy.stats import binomtest

runs = pd.read_csv("chunk_runs.csv")
bm25 = runs.query("retriever == 'bm25' and setting == 'budget'")
wide = bm25.pivot(index="qid", columns="size", values="hit")
rng = np.random.default_rng(44)

for a, b in [(100, 25), (100, 400), (100, 200)]:
    diff = (wide[a] - wide[b]).to_numpy()
    idx = rng.integers(0, len(diff), size=(10_000, len(diff)))
    low, high = np.quantile(diff[idx].mean(axis=1), [0.025, 0.975])
    a_only = int(((wide[a] == 1) & (wide[b] == 0)).sum())
    b_only = int(((wide[b] == 1) & (wide[a] == 0)).sum())
    p = binomtest(a_only, a_only + b_only, 0.5).pvalue if a_only + b_only else 1.0
    print(
        f"{a:>3} vs {b:>3} words: diff {diff.mean():+.3f} [{low:+.3f}, {high:+.3f}]"
        f"  wins {a_only}-{b_only}  McNemar p={p:.3f}"
    )
