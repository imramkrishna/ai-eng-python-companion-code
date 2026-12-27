"""Seed the c24 database with a daily_city_stats table (the Ch 17 shape)."""

import pandas as pd
from sqlalchemy import create_engine

BREAKS = [(9.0, "Good"), (35.4, "Moderate"), (55.4, "Unhealthy for Sensitive Groups"),
          (125.4, "Unhealthy"), (225.4, "Very Unhealthy")]


def category(v: float) -> str | None:
    if pd.isna(v):
        return None
    for upper, name in BREAKS:
        if v <= upper:
            return name
    return "Hazardous"


df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
df["date"] = df["time"].dt.date
daily = df.groupby(["city", "date"]).agg(
    temp_mean=("temperature_2m", "mean"), temp_min=("temperature_2m", "min"),
    temp_max=("temperature_2m", "max"), rain_mm=("precipitation", "sum"),
    pm25_mean=("pm2_5", "mean"), pm25_max=("pm2_5", "max"),
).round(1).reset_index()
daily["aqi_category"] = daily["pm25_mean"].map(category)
engine = create_engine("postgresql+psycopg://postgres:postgres@localhost:5432/c24")
daily.to_sql("daily_city_stats", engine, if_exists="replace", index=False)
with engine.begin() as c:
    c.exec_driver_sql("ALTER TABLE daily_city_stats ADD PRIMARY KEY (city, date)")
print(len(daily), "rows")
