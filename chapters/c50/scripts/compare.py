"""Is model A really better than model B on this golden set? Paired bootstrap."""

from pathlib import Path

import numpy as np
import pandas as pd


def paired_diff(
    df: pd.DataFrame, a: str, b: str, n_boot: int = 10_000, seed: int = 0
) -> tuple[float, float, float]:
    """Mean quality difference A - B over shared cases, with a 95% interval."""
    per_case = df.groupby(["model", "case_id"])["quality"].mean().unstack("model")
    diff = (per_case[a] - per_case[b]).dropna().to_numpy()
    rng = np.random.default_rng(seed)
    samples = rng.choice(diff, size=(n_boot, len(diff)), replace=True).mean(axis=1)
    low, high = np.percentile(samples, [2.5, 97.5])
    return diff.mean(), low, high


if __name__ == "__main__":
    df = pd.read_json(Path("results/bench.jsonl"), lines=True)
    pairs = [
        ("fake-sonnet", "fake-mini"),
        ("fake-local-14b-q4", "fake-local-8b-q4"),
        ("fake-mini", "fake-local-14b-q4"),
    ]
    for a, b in pairs:
        mean, low, high = paired_diff(df, a, b)
        verdict = "real" if low > 0 or high < 0 else "not distinguishable"
        print(f"{a} - {b}: {mean:+.3f} [{low:+.3f}, {high:+.3f}] {verdict}")
