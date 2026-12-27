"""Deterministic facts for the monthly narrative: pandas computes, the LLM only writes."""

from decimal import ROUND_HALF_UP, Decimal

import pandas as pd
from pydantic import BaseModel

from pulse.aqi import PM25_BREAKPOINTS, pm25_category

MIN_VALID_HOURS = 18  # aqi-guide.md: 75% completeness for a daily category
UNHEALTHY = {label for _, _, label in PM25_BREAKPOINTS[3:]}  # Unhealthy or worse


def round_half_up(value: float, places: int = 1) -> float:
    """Round like the AQI guide (35.45 -> 35.5), not like round() (banker's)."""
    quantum = Decimal(1).scaleb(-places)  # 0.1 for places=1
    return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP))


class CityMonth(BaseModel):
    city: str
    pm25_mean: float  # mean of valid daily means, µg/m³
    change_pct: float | None  # vs previous month, percent
    worst_date: str  # ISO date
    worst_pm25: float
    unhealthy_days: int
    valid_days: int
    insufficient_days: int


class MonthlyFacts(BaseModel):
    period: str  # "2025-11"
    previous_period: str
    cities: list[CityMonth]
    highest_city: str
    cleanest_city: str


def daily_pm25(hourly: pd.DataFrame) -> pd.DataFrame:
    """One row per city and day, with the guide's completeness and rounding rules."""
    day = hourly["time"].dt.normalize().rename("date")
    daily = (
        hourly.groupby(["city", day])["pm2_5"]
        .agg(pm25_mean="mean", valid_hours="count")
        .reset_index()
    )
    enough = daily["valid_hours"] >= MIN_VALID_HOURS
    daily["pm25_mean"] = (
        daily["pm25_mean"].where(enough).map(round_half_up, na_action="ignore")
    )
    daily["aqi_category"] = daily["pm25_mean"].map(pm25_category, na_action="ignore")
    return daily


def monthly_facts(hourly: pd.DataFrame, period: str) -> MonthlyFacts:
    month = pd.Period(period, freq="M")
    daily = daily_pm25(hourly)
    in_month = daily["date"].dt.to_period("M")
    cur, prev = daily[in_month == month], daily[in_month == month - 1]
    if cur.empty:
        raise ValueError(f"no readings for {month}")
    prev_mean = prev.groupby("city")["pm25_mean"].mean()

    cities = []
    for city, days in cur.groupby("city"):
        valid = days.dropna(subset=["pm25_mean"])
        worst = valid.loc[valid["pm25_mean"].idxmax()]
        mean = valid["pm25_mean"].mean()
        change = None
        if pd.notna(prev_mean.get(city)):
            change = round_half_up(100 * (mean / prev_mean[city] - 1))
        cities.append(
            CityMonth(
                city=city,
                pm25_mean=round_half_up(mean),
                change_pct=change,
                worst_date=worst["date"].date().isoformat(),
                worst_pm25=worst["pm25_mean"],
                unhealthy_days=int(valid["aqi_category"].isin(UNHEALTHY).sum()),
                valid_days=len(valid),
                insufficient_days=len(days) - len(valid),
            )
        )
    ranked = sorted(cities, key=lambda c: c.pm25_mean)
    return MonthlyFacts(
        period=str(month),
        previous_period=str(month - 1),
        cities=cities,
        highest_city=ranked[-1].city,
        cleanest_city=ranked[0].city,
    )
