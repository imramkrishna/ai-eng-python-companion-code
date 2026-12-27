from pathlib import Path

import numpy as np
import pandas as pd

from pulse.perf import bench, peak_memory

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
DTYPES = {"city": "category", "relative_humidity_2m": "uint8"} | {
    c: "float32"
    for c in ["temperature_2m", "precipitation", "wind_speed_10m", "pm2_5", "pm10"]
}
df = pd.read_csv(CSV, parse_dates=["time"], dtype=DTYPES, engine="pyarrow")

EDGES = [-np.inf, 9.0, 35.4, 55.4, 125.4, 225.4, np.inf]
LABELS = ["Good", "Moderate", "USG", "Unhealthy", "Very Unhealthy", "Hazardous"]


def category_scalar(value: float) -> str | None:
    if value != value:  # NaN is the only float not equal to itself
        return None
    for upper, label in zip(EDGES[1:], LABELS):
        if value <= upper:
            return label
    raise AssertionError("unreachable")


def with_map(s: pd.Series) -> pd.Series:
    return s.map(category_scalar)


def with_cut(s: pd.Series) -> pd.Series:
    return pd.cut(s, bins=EDGES, labels=LABELS, right=True)


a, b = with_map(df["pm2_5"]), with_cut(df["pm2_5"])
assert (a.fillna("NA") == b.astype(object).fillna("NA")).all()
print(bench(lambda: with_map(df["pm2_5"]), label="Series.map(scalar)", repeat=3))
print(bench(lambda: with_cut(df["pm2_5"]), label="pd.cut", repeat=10))
print(f"labels as str: {a.memory_usage(deep=True) / 1e6:.2f} MB | "
      f"as {b.dtype.name}: {b.memory_usage(deep=True) / 1e6:.2f} MB")


def monthly_defensive(d: pd.DataFrame) -> pd.Series:
    d = d.copy()  # "just to be safe"
    d = d[d["pm2_5"].notna()].copy()
    d["month"] = d["time"].dt.month
    return d.groupby(["city", "month"], observed=True)["pm2_5"].mean()


def monthly_lean(d: pd.DataFrame) -> pd.Series:
    return (
        d.loc[d["pm2_5"].notna(), ["city", "time", "pm2_5"]]
        .assign(month=lambda x: x["time"].dt.month)
        .groupby(["city", "month"], observed=True)["pm2_5"]
        .mean()
    )


for fn in (monthly_defensive, monthly_lean):
    result, peak = peak_memory(lambda f=fn: f(df))
    timing = bench(lambda f=fn: f(df), label=fn.__name__, repeat=5)
    print(f"{timing}  peak {peak / 1e6:5.1f} MB")
pd.testing.assert_series_equal(monthly_defensive(df), monthly_lean(df))
