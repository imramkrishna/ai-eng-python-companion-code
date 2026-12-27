"""Score naive forecasts on 2025 before training anything."""

import pandas as pd

from pulse.ml import TARGET, build_daily_frame, regression_metrics, split_by_date

hourly = pd.read_csv("data/multiyear/pulse_hourly_2022_2025.csv", parse_dates=["time"])
labeled = build_daily_frame(hourly).dropna(subset=[TARGET])
train, test = split_by_date(labeled, "2025-01-01")
print(f"train {len(train):,} rows to {train['date'].max():%Y-%m-%d}, "
      f"test {len(test):,} rows")

city_means = train.groupby("city")[TARGET].mean()
baselines = {
    "global mean": pd.Series(train[TARGET].mean(), index=test.index),
    "city mean": test["city"].map(city_means),
    "7-day mean": test["pm25_roll7"],
    "persistence": test["pm25_mean"].fillna(test["pm25_roll7"]),
}
scores = {name: regression_metrics(test[TARGET], p) for name, p in baselines.items()}
print(pd.DataFrame(scores).T.round(3))
