"""Random vs stratified sampling, the CLT, and bootstrap confidence intervals."""

import numpy as np
from scipy import stats

from analysis.data import load_daily

rng = np.random.default_rng(13)
daily = load_daily()
truth = daily["pm2_5"].mean()
print(f"population mean of {len(daily)} city-days: {truth:.2f}")


# 1. Estimate the mean from 100 city-days, 2,000 times, two ways
def simple(n: int) -> float:
    return daily["pm2_5"].sample(n, random_state=rng).mean()


def stratified(n: int) -> float:
    # proportional allocation: every stratum keeps its share, so no reweighting
    frac = n / len(daily)
    parts = daily.groupby(["city", "season"], observed=True)["pm2_5"]
    sample = parts.sample(frac=frac, random_state=rng)
    return sample.mean()


for name, fn in [("simple", simple), ("stratified", stratified)]:
    estimates = np.array([fn(100) for _ in range(2_000)])
    print(f"{name:>10}: mean={estimates.mean():.2f}  std error={estimates.std():.2f}")

# 2. Central limit theorem: means of n skewed values
x = daily["pm2_5"].to_numpy()
print(f"\npopulation: skew={stats.skew(x):.2f}, sigma={x.std():.2f}")
for n in (2, 10, 50):
    means = rng.choice(x, size=(20_000, n)).mean(axis=1)
    print(
        f"n={n:>2}: SE={means.std():5.2f} (sigma/sqrt(n)={x.std() / np.sqrt(n):5.2f})"
        f"  skew={stats.skew(means):.2f}"
    )

# 3. Bootstrap CI for the median daily PM2.5, Kathmandu post-monsoon
ktm = daily.query("city == 'Kathmandu' and season == 'post-monsoon'")["pm2_5"]
res = stats.bootstrap(
    (ktm,), np.median, confidence_level=0.95, n_resamples=9_999, method="BCa", rng=rng
)
ci = res.confidence_interval
print(
    f"\nmedian={np.median(ktm):.1f}, 95% BCa CI [{ci.low:.1f}, {ci.high:.1f}],"
    f" n={len(ktm)}"
)
