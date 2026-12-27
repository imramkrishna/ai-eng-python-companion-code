"""Calendar features and daily summaries for Pulse readings."""

from __future__ import annotations

import pandas as pd

SEASONS = ["winter", "pre-monsoon", "monsoon", "post-monsoon"]
_MONTH_TO_SEASON = {
    12: "winter", 1: "winter", 2: "winter",
    3: "pre-monsoon", 4: "pre-monsoon", 5: "pre-monsoon",
    6: "monsoon", 7: "monsoon", 8: "monsoon", 9: "monsoon",
    10: "post-monsoon", 11: "post-monsoon",
}  # fmt: skip
AQI_LEVELS = [
    "Good",
    "Moderate",
    "Unhealthy for Sensitive Groups",
    "Unhealthy",
    "Very Unhealthy",
    "Hazardous",
]
_AQI_EDGES = [0.0, 9.0, 35.4, 55.4, 125.4, 225.4, float("inf")]


def aqi_levels(pm25: pd.Series) -> pd.Series:
    """Vectorized EPA PM2.5 category as an ordered categorical."""
    return pd.cut(
        pm25.round(1),
        bins=_AQI_EDGES,
        labels=AQI_LEVELS,
        include_lowest=True,
        ordered=True,
    )


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add month, hour, dayofweek and Nepali season from the local `time`."""
    t = df["time"].dt
    season = t.month.map(_MONTH_TO_SEASON)
    return df.assign(
        month=t.month.astype("int8"),
        hour=t.hour.astype("int8"),
        dayofweek=t.day_of_week.astype("int8"),
        season=pd.Categorical(season, categories=SEASONS),
    )


def daily_summary(df: pd.DataFrame, min_hours: int = 18) -> pd.DataFrame:
    """One row per city and local day, shaped like `daily_city_stats`.

    PM2.5 daily values need at least `min_hours` valid hours (75% of 24).
    """
    daily = (
        df.set_index("time")
        .groupby("city")
        .resample("D")
        .agg(
            temp_mean=("temperature_2m", "mean"),
            temp_min=("temperature_2m", "min"),
            temp_max=("temperature_2m", "max"),
            rain_mm=("precipitation", "sum"),
            pm25_mean=("pm2_5", "mean"),
            pm25_max=("pm2_5", "max"),
            pm25_hours=("pm2_5", "count"),
        )
        .reset_index()
        .rename(columns={"time": "date"})
    )
    thin = daily["pm25_hours"] < min_hours
    daily.loc[thin, ["pm25_mean", "pm25_max"]] = float("nan")
    daily["date"] = daily["date"].dt.date
    daily["aqi_category"] = aqi_levels(daily["pm25_mean"])
    return daily.drop(columns="pm25_hours").round(
        {"temp_mean": 1, "rain_mm": 1, "pm25_mean": 1}
    )
