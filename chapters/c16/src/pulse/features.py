"""Stand-in for Chapter 11's canonical features module (same public API)."""

from __future__ import annotations

import pandas as pd

SEASON_BY_MONTH = {
    12: "winter", 1: "winter", 2: "winter",
    3: "pre-monsoon", 4: "pre-monsoon", 5: "pre-monsoon",
    6: "monsoon", 7: "monsoon", 8: "monsoon", 9: "monsoon",
    10: "post-monsoon", 11: "post-monsoon",
}


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    t = df["time"]
    return df.assign(
        month=t.dt.month,
        hour=t.dt.hour,
        dayofweek=t.dt.dayofweek,
        season=t.dt.month.map(SEASON_BY_MONTH),
    )
