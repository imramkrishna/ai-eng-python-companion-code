"""Fit and use probability distributions with scipy.stats."""

import numpy as np
from scipy import stats

from analysis.data import load_daily, load_hourly

hourly = load_hourly()
winter = hourly.query("city == 'Kathmandu' and season == 'winter'")["pm2_5"].dropna()

# 1. Lognormal fit: log(X) ~ Normal(mu, sigma)  <=>  lognorm(s=sigma, scale=e^mu)
s, loc, scale = stats.lognorm.fit(winter, floc=0)
fitted = stats.lognorm(s, loc=loc, scale=scale)  # a frozen distribution
print(f"fit: sigma={s:.3f}, median=e^mu={scale:.1f} µg/m³")
print(
    f"P(hour > 125.4) model={fitted.sf(125.4):.3f} data={(winter > 125.4).mean():.3f}"
)
print(f"95th percentile model={fitted.ppf(0.95):.1f} data={winter.quantile(0.95):.1f}")

# 2. Binomial: days at "Unhealthy for Sensitive Groups" or worse in 30 days
daily = load_daily().query("city == 'Kathmandu' and season == 'pre-monsoon'")
p = (daily["pm2_5"] > 35.4).mean()
days = stats.binom(n=30, p=p)
print(f"\np(bad day)={p:.3f}, expected per 30 days={days.mean():.1f}")
print(f"P(10 or more bad days)={days.sf(9):.3f}")

# 3. Poisson: rainy hours per winter day (a count of rare events)
counts = load_daily().query("season == 'winter'")["rain_hours"]
rate = counts.mean()
print(f"\nrainy hours/day: mean={rate:.2f}, variance={counts.var():.2f}")
print(
    f"P(dry day) Poisson={stats.poisson(rate).pmf(0):.3f}"
    f" data={(counts == 0).mean():.3f}"
)

# 4. Simulation: does it match the exact binomial answer?
rng = np.random.default_rng(13)
sims = rng.binomial(n=30, p=p, size=100_000)
print(f"\nsimulated P(10 or more)={(sims >= 10).mean():.3f}")
