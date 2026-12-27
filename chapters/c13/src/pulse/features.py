"""Stub of Chapter 11's features module (only what Chapter 13 uses)."""

import pandas as pd

SEASONS = {12: "winter", 1: "winter", 2: "winter", 3: "pre-monsoon", 4: "pre-monsoon",
           5: "pre-monsoon", 6: "monsoon", 7: "monsoon", 8: "monsoon", 9: "monsoon",
           10: "post-monsoon", 11: "post-monsoon"}


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    t = df["time"].dt
    return df.assign(month=t.month, hour=t.hour, dayofweek=t.dayofweek,
                     season=t.month.map(SEASONS))
