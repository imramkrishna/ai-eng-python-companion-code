"""Load the Pulse sample and build the daily table used throughout Chapter 13."""

from pathlib import Path

import pandas as pd

from pulse.features import add_calendar_features

DATA = Path("data/pulse_hourly_2025.csv")
SEASON_ORDER = ["winter", "pre-monsoon", "monsoon", "post-monsoon"]


def load_hourly(path: Path = DATA) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["time"])
    df = add_calendar_features(df)
    df["season"] = pd.Categorical(df["season"], categories=SEASON_ORDER, ordered=True)
    return df


def load_daily(path: Path = DATA, min_hours: int = 18) -> pd.DataFrame:
    """One row per city and day; days with too few PM2.5 hours are dropped."""
    hourly = load_hourly(path)
    daily = (
        hourly.groupby(["city", hourly["time"].dt.normalize().rename("date")])
        .agg(
            pm2_5=("pm2_5", "mean"),
            pm_hours=("pm2_5", "count"),
            temperature=("temperature_2m", "mean"),
            humidity=("relative_humidity_2m", "mean"),
            wind=("wind_speed_10m", "mean"),
            rain_mm=("precipitation", "sum"),
            rain_hours=("precipitation", lambda s: int((s > 0).sum())),
            month=("month", "first"),
            season=("season", "first"),
        )
        .reset_index()
    )
    return daily[daily["pm_hours"] >= min_hours].reset_index(drop=True)
