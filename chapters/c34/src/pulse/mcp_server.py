"""Pulse MCP server: read-only weather and air-quality tools for AI agents."""

import os
from datetime import date
from functools import cache
from pathlib import Path
from typing import Annotated

import pandas as pd
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import BaseModel, Field

from pulse.aqi import pm25_category

DATA_CSV = Path(os.environ.get("PULSE_CSV", "data/pulse_hourly_2025.csv"))
CITIES = ["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]

mcp = FastMCP(
    name="pulse",
    instructions=(
        "Read-only access to Pulse weather and air-quality data for five Nepali "
        "cities in 2025. Use get_daily_stats for numbers, aqi_category to label "
        "a PM2.5 value, and the pulse://cities resource for the city list."
    ),
)


class DailyStats(BaseModel):
    city: str
    date: date
    temp_mean: float | None
    temp_max: float | None
    rain_mm: float
    pm25_mean: float | None
    pm25_max: float | None
    aqi_category: str | None


@cache
def _daily() -> pd.DataFrame:
    """Aggregate hourly readings to one row per city and day (cached)."""
    df = pd.read_csv(DATA_CSV, parse_dates=["time"])
    df["city"] = df["city"].str.lower()
    df["date"] = df["time"].dt.date
    return df.groupby(["city", "date"]).agg(
        temp_mean=("temperature_2m", "mean"),
        temp_max=("temperature_2m", "max"),
        rain_mm=("precipitation", "sum"),
        pm25_mean=("pm2_5", "mean"),
        pm25_max=("pm2_5", "max"),
    )


def _clean(x: float) -> float | None:
    return None if pd.isna(x) else round(float(x), 1)


@mcp.tool(annotations={"readOnlyHint": True})
def get_daily_stats(
    city: Annotated[str, Field(description="City name, e.g. 'kathmandu'")],
    day: Annotated[date, Field(description="Calendar day in 2025, YYYY-MM-DD")],
) -> DailyStats:
    """Return daily temperature, rain and PM2.5 statistics for one city."""
    key = city.strip().lower()
    if key not in CITIES:
        raise ToolError(f"Unknown city {city!r}. Known cities: {', '.join(CITIES)}")
    try:
        row = _daily().loc[(key, day)]
    except KeyError:
        raise ToolError(f"No data for {key} on {day.isoformat()}") from None
    pm25 = _clean(row["pm25_mean"])
    return DailyStats(
        city=key,
        date=day,
        temp_mean=_clean(row["temp_mean"]),
        temp_max=_clean(row["temp_max"]),
        rain_mm=round(float(row["rain_mm"]), 1),
        pm25_mean=pm25,
        pm25_max=_clean(row["pm25_max"]),
        aqi_category=None if pm25 is None else pm25_category(pm25),
    )


@mcp.tool(annotations={"readOnlyHint": True})
def aqi_category(
    pm25: Annotated[float, Field(ge=0, description="PM2.5 in µg/m³ (24-h mean)")],
) -> str:
    """Classify a 24-hour PM2.5 value with the US EPA 2024 categories."""
    return pm25_category(pm25)


@mcp.resource("pulse://cities", mime_type="application/json")
def cities() -> list[str]:
    """The cities Pulse covers."""
    return CITIES


@mcp.resource("pulse://cities/{city}/summary")
def city_summary(city: str) -> str:
    """A one-paragraph 2025 air-quality summary for a city."""
    df = _daily().loc[city.lower()]
    worst = df["pm25_mean"].idxmax()
    return (
        f"{city.title()} 2025: mean PM2.5 {df['pm25_mean'].mean():.1f} µg/m³, "
        f"worst day {worst} at {df['pm25_mean'].max():.1f} µg/m³, "
        f"rain {df['rain_mm'].sum():.0f} mm."
    )


@mcp.prompt
def air_quality_briefing(city: str, day: str) -> str:
    """Draft a short public air-quality briefing for one city and day."""
    return (
        f"Write a three-sentence air-quality briefing for {city} on {day}. "
        "First call get_daily_stats, then state the AQI category, the mean and "
        "peak PM2.5, and one practical health recommendation. Do not invent data."
    )


if __name__ == "__main__":
    mcp.run()  # stdio by default: the host launches us as a subprocess
