import math
from pathlib import Path

import numpy as np
import pandas as pd

from pulse.perf import bench

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
df = pd.read_csv(CSV, parse_dates=["time"], engine="pyarrow")
B, C = 17.62, 243.12  # Magnus coefficients for water, -45..60 C


def dew_point(temp_c: float, rh: float) -> float:
    gamma = math.log(rh / 100) + B * temp_c / (C + temp_c)
    return C * gamma / (B - gamma)


def with_iterrows(d: pd.DataFrame) -> pd.Series:
    out = [dew_point(row["temperature_2m"], row["relative_humidity_2m"])
           for _, row in d.iterrows()]
    return pd.Series(out, index=d.index)


def with_apply(d: pd.DataFrame) -> pd.Series:
    return d.apply(
        lambda row: dew_point(row["temperature_2m"], row["relative_humidity_2m"]),
        axis=1,
    )


def with_zip(d: pd.DataFrame) -> pd.Series:
    temps = d["temperature_2m"].tolist()
    rhs = d["relative_humidity_2m"].tolist()
    return pd.Series([dew_point(t, h) for t, h in zip(temps, rhs)], index=d.index)


def vectorized(d: pd.DataFrame) -> pd.Series:
    t, rh = d["temperature_2m"], d["relative_humidity_2m"]
    gamma = np.log(rh / 100) + B * t / (C + t)
    return C * gamma / (B - gamma)


expected = vectorized(df)
for fn, repeat in [(with_iterrows, 2), (with_apply, 2), (with_zip, 5),
                   (vectorized, 20)]:
    pd.testing.assert_series_equal(fn(df), expected, check_names=False)
    print(bench(lambda f=fn: f(df), label=fn.__name__, repeat=repeat))
