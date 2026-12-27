"""Average PM2.5 per city with pandas."""

import pandas as pd

df = pd.read_csv("data/pulse_hourly_2025.csv")
summary = df.groupby("city")["pm2_5"].agg(["mean", "max", "count"]).round(1)
summary["missing_h"] = df["pm2_5"].isna().groupby(df["city"]).sum()
print(summary.sort_values("mean", ascending=False))
