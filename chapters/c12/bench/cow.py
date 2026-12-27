import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from pulse.perf import peak_memory

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
df = pd.read_csv(CSV, parse_dates=["time"], engine="pyarrow")

_, eager = peak_memory(lambda: df.copy())
lazy_df, lazy = peak_memory(
    lambda: df.rename(columns={"pm2_5": "pm25"}).reset_index(drop=True)
)
print(f"df.copy():            {eager / 1e6:6.1f} MB allocated")
print(f"rename + reset_index: {lazy / 1e6:6.1f} MB allocated")
print(
    "shares memory:",
    np.shares_memory(lazy_df["pm25"].to_numpy(), df["pm2_5"].to_numpy()),
)

lazy_df.loc[0, "pm25"] = -1.0  # first write copies just this column
print(
    "after write:",
    np.shares_memory(lazy_df["pm25"].to_numpy(), df["pm2_5"].to_numpy()),
    "| original untouched:",
    df.loc[0, "pm2_5"],
)

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    df[df["city"] == "Kathmandu"]["pm2_5"] = 0.0  # chained assignment
print(caught[0].category.__name__, "| zeros written:", (df["pm2_5"] == 0).sum())
df.loc[df["city"] == "Kathmandu", "pm2_5"] = df["pm2_5"].clip(upper=500)
