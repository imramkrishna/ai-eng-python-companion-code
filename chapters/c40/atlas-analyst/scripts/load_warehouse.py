"""Stand-in for `pulse-etl backfill`: build daily_city_stats from the sample CSV."""

import sys

import pandas as pd
from sqlalchemy import create_engine

BREAKS = [
    (9.0, "Good"),
    (35.4, "Moderate"),
    (55.4, "Unhealthy for Sensitive Groups"),
    (125.4, "Unhealthy"),
    (225.4, "Very Unhealthy"),
    (float("inf"), "Hazardous"),
]


def category(value: float) -> str | None:
    if pd.isna(value):
        return None
    return next(name for upper, name in BREAKS if value <= upper)


def main(csv_path: str, url: str) -> None:
    df = pd.read_csv(csv_path, parse_dates=["time"])
    df["date"] = df["time"].dt.date
    g = df.groupby(["city", "date"])
    daily = g.agg(
        temp_mean=("temperature_2m", "mean"),
        temp_min=("temperature_2m", "min"),
        temp_max=("temperature_2m", "max"),
        rain_mm=("precipitation", "sum"),
        pm25_mean=("pm2_5", "mean"),
        pm25_max=("pm2_5", "max"),
        pm25_n=("pm2_5", "count"),
    ).reset_index()
    daily.loc[daily["pm25_n"] < 18, "pm25_mean"] = None  # 75% completeness rule
    daily["pm25_mean"] = daily["pm25_mean"].round(1)
    daily["aqi_category"] = daily["pm25_mean"].map(category)
    daily = daily.drop(columns="pm25_n")
    engine = create_engine(url)
    daily.to_sql("daily_city_stats", engine, if_exists="replace", index=False)
    print(f"daily_city_stats: {len(daily):,} rows")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
