"""Covariance and three kinds of correlation on the daily table."""

import pandas as pd
from scipy import stats

from analysis.data import load_daily

pd.set_option("display.width", 88)
daily = load_daily()
cols = ["pm2_5", "temperature", "humidity", "wind", "rain_mm"]

print(daily[["pm2_5", "temperature"]].cov().round(1), "\n")
print(daily[cols].corr(method="pearson").round(2), "\n")

rows = {}
for col in cols[1:]:
    x, y = daily[col], daily["pm2_5"]
    rows[col] = {
        "pearson": stats.pearsonr(x, y).statistic,
        "spearman": stats.spearmanr(x, y).statistic,
        "kendall": stats.kendalltau(x, y).statistic,
    }
print(pd.DataFrame(rows).T.round(2), "\n")

r = stats.pearsonr(daily["temperature"], daily["pm2_5"])
low, high = r.confidence_interval(confidence_level=0.95)
print(f"temperature vs PM2.5: r={r.statistic:.3f}, 95% CI [{low:.3f}, {high:.3f}]")

# The same relationship inside a single month (Kathmandu, January)
jan = daily.query("city == 'Kathmandu' and month == 1")
r_jan = stats.pearsonr(jan["temperature"], jan["pm2_5"])
print(f"Kathmandu, January only: r={r_jan.statistic:.3f}, p={r_jan.pvalue:.2f}")
