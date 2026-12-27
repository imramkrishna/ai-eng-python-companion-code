"""Center, spread and shape of hourly PM2.5, per city."""

import pandas as pd
from scipy import stats

from analysis.data import load_hourly

pd.set_option("display.width", 88)


def describe(s: pd.Series) -> pd.Series:
    s = s.dropna()
    q05, q25, q50, q75, q95 = s.quantile([0.05, 0.25, 0.5, 0.75, 0.95])
    return pd.Series(
        {
            "mean": s.mean(),
            "median": q50,
            "mode": s.round().mode().iloc[0],  # mode of whole-number bins
            "std": s.std(),  # sample std, ddof=1
            "IQR": q75 - q25,
            "p05": q05,
            "p95": q95,
            "skew": stats.skew(s),
            "kurt": stats.kurtosis(s),  # excess kurtosis: normal = 0
        }
    )


hourly = load_hourly()
table = hourly.groupby("city")["pm2_5"].apply(describe).unstack()
print(table.round(2))
