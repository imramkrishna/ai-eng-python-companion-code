"""Clean the 2025 hourly data and write the daily table for Part III."""

import logging
from pathlib import Path

import pandas as pd

from pulse.clean import default_pipeline
from pulse.features import add_calendar_features, daily_summary

pd.set_option("display.width", 88)
logging.basicConfig(level=logging.WARNING)


def main(data_dir: Path = Path("data")) -> None:
    raw = pd.read_csv(data_dir / "pulse_hourly_2025.csv", parse_dates=["time"])
    pipe = default_pipeline()
    hourly = add_calendar_features(pipe.run(raw))
    daily = daily_summary(hourly)

    out = data_dir / "processed"
    out.mkdir(exist_ok=True)
    hourly.to_parquet(out / "pulse_hourly_clean_2025.parquet", index=False)
    daily.to_parquet(out / "pulse_daily_2025.parquet", index=False)

    print(pipe.report_frame()[["rows_out", "cells_changed", "nulls_after"]])
    print(
        f"daily rows: {len(daily)}; days without a valid PM2.5 mean: "
        f"{daily['pm25_mean'].isna().sum()}"
    )
    worst = pd.crosstab(daily["city"], daily["aqi_category"]).iloc[:, 3:5]
    print(worst)


if __name__ == "__main__":
    main()
