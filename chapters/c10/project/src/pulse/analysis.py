"""Reusable pandas analyses for Pulse: enrichment, pivots and worst windows."""

from pathlib import Path

import pandas as pd

SEASONS = {
    12: "winter", 1: "winter", 2: "winter",
    3: "pre-monsoon", 4: "pre-monsoon", 5: "pre-monsoon",
    6: "monsoon", 7: "monsoon", 8: "monsoon", 9: "monsoon",
    10: "post-monsoon", 11: "post-monsoon",
}  # fmt: skip
SEASON_ORDER = ["winter", "pre-monsoon", "monsoon", "post-monsoon"]
STATION_COLUMNS = ["city", "province", "district", "elevation_m"]


def load_hourly(path: Path) -> pd.DataFrame:
    """Read the tidy hourly CSV and add calendar columns used by the analyses."""
    df = pd.read_csv(path, parse_dates=["time"])
    return df.assign(
        date=lambda d: d["time"].dt.normalize(),
        month=lambda d: d["time"].dt.month,
        season=lambda d: pd.Categorical(
            d["month"].map(SEASONS), categories=SEASON_ORDER, ordered=True
        ),
    )


def attach_stations(hourly: pd.DataFrame, stations: pd.DataFrame) -> pd.DataFrame:
    """Left-join station metadata; fail loudly on duplicate or unknown cities."""
    merged = hourly.merge(
        stations[STATION_COLUMNS],
        on="city",
        how="left",
        validate="many_to_one",
        indicator=True,
    )
    unmatched = merged.loc[merged["_merge"] == "left_only", "city"].unique()
    if len(unmatched) > 0:
        raise ValueError(f"cities missing from stations sheet: {list(unmatched)}")
    return merged.drop(columns="_merge")


def monthly_pm25(hourly: pd.DataFrame) -> pd.DataFrame:
    """Month x city table of mean PM2.5 with an 'All' margin."""
    table = hourly.pivot_table(
        index="month", columns="city", values="pm2_5", aggfunc="mean", margins=True
    )
    return table.round(1)


def province_season(enriched: pd.DataFrame) -> pd.DataFrame:
    """Mean PM2.5 per province (rows) and season (columns)."""
    return (
        enriched.groupby(["province", "season"])["pm2_5"]
        .mean()
        .unstack("season")
        .sort_values("winter", ascending=False)
        .round(1)
    )


def worst_24h(hourly: pd.DataFrame, min_hours: int = 18) -> pd.DataFrame:
    """Per city, the 24-hour window with the highest mean PM2.5."""
    ts = hourly.sort_values(["city", "time"]).set_index("time")
    roll = ts.groupby("city")["pm2_5"].rolling("24h", min_periods=min_hours).mean()
    if roll.isna().all():
        raise ValueError("no 24-hour window has enough valid readings")
    idx = roll.groupby(level="city").idxmax().dropna()
    return (
        roll.loc[idx.to_list()]
        .reset_index(name="pm25_24h")
        .rename(columns={"time": "end"})
        .assign(
            start=lambda d: d["end"] - pd.Timedelta(hours=23),
            pm25_24h=lambda d: d["pm25_24h"].round(1),
        )
        .sort_values("pm25_24h", ascending=False)
        .loc[:, ["city", "start", "end", "pm25_24h"]]
        .reset_index(drop=True)
    )
