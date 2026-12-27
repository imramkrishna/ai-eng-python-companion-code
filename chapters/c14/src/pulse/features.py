"""Calendar features (Chapter 11) -- minimal stand-in for Chapter 14 runs."""

import pandas as pd

SEASONS = {
    12: "winter",
    1: "winter",
    2: "winter",
    3: "pre-monsoon",
    4: "pre-monsoon",
    5: "pre-monsoon",
    6: "monsoon",
    7: "monsoon",
    8: "monsoon",
    9: "monsoon",
    10: "post-monsoon",
    11: "post-monsoon",
}
SEASON_ORDER = ["winter", "pre-monsoon", "monsoon", "post-monsoon"]


def add_calendar_features(df: pd.DataFrame, time_col: str = "time") -> pd.DataFrame:
    t = df[time_col].dt
    return df.assign(
        month=t.month,
        hour=t.hour,
        dayofweek=t.dayofweek,
        season=pd.Categorical(
            t.month.map(SEASONS), categories=SEASON_ORDER, ordered=True
        ),
    )
