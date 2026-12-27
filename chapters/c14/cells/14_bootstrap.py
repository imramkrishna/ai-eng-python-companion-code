winter_days = daily[daily["time"].dt.month.isin([12, 1, 2])]
wide = winter_days.pivot(index="time", columns="city", values="pm2_5").dropna()
diff = (wide["Biratnagar"] - wide["Kathmandu"]).to_numpy()
print(f"lag-1 autocorrelation of daily differences: {pd.Series(diff).autocorr():.2f}")
rng = np.random.default_rng(14)

naive = stats.bootstrap((diff,), np.mean, rng=rng).confidence_interval


def block_bootstrap_ci(x: np.ndarray, block: int, n: int = 5000) -> np.ndarray:
    """Percentile CI for the mean, resampling contiguous blocks of days."""
    starts = rng.integers(0, len(x) - block + 1, size=(n, len(x) // block))
    idx = (starts[..., None] + np.arange(block)).reshape(n, -1)
    return np.percentile(x[idx].mean(axis=1), [2.5, 97.5])


blocked = block_bootstrap_ci(diff, block=7)
print(f"winter days: {len(diff)}, mean difference {diff.mean():.1f} µg/m³")
print(f"naive 95% CI:   [{naive.low:.1f}, {naive.high:.1f}]")
print(f"7-day block CI: [{blocked[0]:.1f}, {blocked[1]:.1f}]")
