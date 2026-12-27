"""Compute everything a monthly report shows, independent of output format."""

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from pulse.aqi import PM25_BREAKPOINTS, pm25_category

TZ = ZoneInfo("Asia/Kathmandu")
CATEGORIES = [label for _, label in PM25_BREAKPOINTS]
UNHEALTHY = set(CATEGORIES[3:])  # "Unhealthy" and worse
REQUIRED = {"time", "city", "temperature_2m", "precipitation", "pm2_5"}


@dataclass(frozen=True)
class ReportData:
    period: pd.Period
    daily: pd.DataFrame  # one row per city and day (daily_city_stats + coverage)
    summary: pd.DataFrame  # one row per city
    categories: pd.DataFrame  # days per AQI category, cities x categories
    highlights: list[str]
    fingerprint: str  # sha256 of the input data, for idempotent publishing
    generated_at: datetime = field(default_factory=lambda: datetime.now(TZ))


def daily_stats(hourly: pd.DataFrame) -> pd.DataFrame:
    """Aggregate tidy hourly readings to the daily_city_stats shape (Chapter 17)."""
    day = hourly["time"].dt.normalize().rename("date")
    daily = (
        hourly.groupby(["city", day])
        .agg(
            temp_mean=("temperature_2m", "mean"),
            temp_min=("temperature_2m", "min"),
            temp_max=("temperature_2m", "max"),
            rain_mm=("precipitation", "sum"),
            pm25_mean=("pm2_5", "mean"),
            pm25_max=("pm2_5", "max"),
            pm25_hours=("pm2_5", "count"),  # non-null hours, for coverage
        )
        .reset_index()
    )
    daily["aqi_category"] = daily["pm25_mean"].map(pm25_category, na_action="ignore")
    return daily


def prepare_report_data(hourly: pd.DataFrame, period: str) -> ReportData:
    missing = REQUIRED - set(hourly.columns)
    if missing:
        raise ValueError(f"input lacks columns: {sorted(missing)}")
    month = pd.Period(period, freq="M")
    daily_all = daily_stats(hourly)
    in_month = daily_all["date"].dt.to_period("M")
    daily = daily_all[in_month == month].reset_index(drop=True)
    if daily.empty:
        raise ValueError(f"no readings for {month}")
    prev = daily_all[in_month == month - 1]

    hours = month.days_in_month * 24
    summary = daily.groupby("city").agg(
        pm25_mean=("pm25_mean", "mean"),
        worst_day=("pm25_mean", "max"),
        worst_date=("pm25_mean", "idxmax"),
        unhealthy_days=("aqi_category", lambda s: s.isin(UNHEALTHY).sum()),
        temp_mean=("temp_mean", "mean"),
        rain_mm=("rain_mm", "sum"),
        coverage_pct=("pm25_hours", lambda s: 100 * s.sum() / hours),
    )
    summary["worst_date"] = daily.loc[summary["worst_date"], "date"].to_numpy()
    prev_mean = prev.groupby("city")["pm25_mean"].mean()
    summary["change_pct"] = 100 * (summary["pm25_mean"] / prev_mean - 1)
    summary = summary.reset_index()

    categories = (
        pd.crosstab(daily["city"], daily["aqi_category"])
        .reindex(columns=CATEGORIES, fill_value=0)
        .rename_axis(index="city", columns=None)
    )
    raw = month_slice(hourly, month).to_csv(index=False).encode()
    return ReportData(
        period=month,
        daily=daily,
        summary=summary,
        categories=categories,
        highlights=make_highlights(summary),
        fingerprint=hashlib.sha256(raw).hexdigest(),
    )


def month_slice(hourly: pd.DataFrame, month: pd.Period) -> pd.DataFrame:
    mask = hourly["time"].dt.to_period("M") == month
    return hourly.loc[mask].sort_values(["city", "time"])


def make_highlights(summary: pd.DataFrame) -> list[str]:
    """Rule-based sentences; Chapter 28 replaces these with an LLM narrative."""
    worst = summary.loc[summary["pm25_mean"].idxmax()]
    best = summary.loc[summary["pm25_mean"].idxmin()]
    lines = [
        (
            f"{worst.city} had the highest mean PM2.5 ({worst.pm25_mean:.1f} µg/m³), "
            f"peaking at {worst.worst_day:.1f} on {worst.worst_date:%d %b}."
        ),
        f"{best.city} was cleanest at {best.pm25_mean:.1f} µg/m³.",
    ]
    if summary["change_pct"].notna().all():
        avg = summary["change_pct"].mean()
        trend = "improved" if avg < 0 else "worsened"
        lines.append(f"Air quality {trend} {abs(avg):.0f}% versus last month.")
    gaps = summary[summary["coverage_pct"] < 95]
    for row in gaps.itertuples():
        lines.append(
            f"{row.city} PM2.5 coverage was {row.coverage_pct:.0f}%; "
            "treat its figures with care."
        )
    return lines
