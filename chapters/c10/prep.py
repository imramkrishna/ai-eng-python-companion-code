import numpy as np
import pandas as pd

SEASONS = {12: "winter", 1: "winter", 2: "winter", 3: "pre-monsoon", 4: "pre-monsoon",
           5: "pre-monsoon", 6: "monsoon", 7: "monsoon", 8: "monsoon", 9: "monsoon",
           10: "post-monsoon", 11: "post-monsoon"}
SEASON_ORDER = ["winter", "pre-monsoon", "monsoon", "post-monsoon"]
AQI_BINS = [0, 9.0, 35.4, 55.4, 125.4, 225.4, np.inf]
AQI_LABELS = ["Good", "Moderate", "USG", "Unhealthy", "Very Unhealthy", "Hazardous"]


def pm25_categories(pm25: pd.Series) -> pd.Series:
    truncated = np.trunc(pm25 * 10) / 10
    return pd.cut(truncated, AQI_BINS, labels=AQI_LABELS, include_lowest=True)


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    return df.assign(
        date=lambda d: d["time"].dt.normalize(),
        month=lambda d: d["time"].dt.month,
        season=lambda d: pd.Categorical(
            d["month"].map(SEASONS), categories=SEASON_ORDER, ordered=True
        ),
        pm25_hi=lambda d: d["pm2_5"] > 55.4,
    )
