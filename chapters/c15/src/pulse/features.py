"""Stub of Chapter 11's module (canon API) so Chapter 15 code runs."""

import pandas as pd

SEASONS = {12: "winter", 1: "winter", 2: "winter", 3: "pre-monsoon", 4: "pre-monsoon",
           5: "pre-monsoon", 6: "monsoon", 7: "monsoon", 8: "monsoon", 9: "monsoon",
           10: "post-monsoon", 11: "post-monsoon"}


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["month"] = out["time"].dt.month
    out["hour"] = out["time"].dt.hour
    out["dayofweek"] = out["time"].dt.dayofweek
    out["season"] = out["month"].map(SEASONS)
    return out
