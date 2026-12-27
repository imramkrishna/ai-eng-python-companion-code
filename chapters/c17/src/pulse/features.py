import pandas as pd

SEASONS = {12: "winter", 1: "winter", 2: "winter", 3: "pre-monsoon", 4: "pre-monsoon",
           5: "pre-monsoon", 6: "monsoon", 7: "monsoon", 8: "monsoon", 9: "monsoon",
           10: "post-monsoon", 11: "post-monsoon"}


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    t = df["time"].dt
    return df.assign(month=t.month, hour=t.hour, dayofweek=t.dayofweek,
                     season=t.month.map(SEASONS))


def daily_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.assign(date=df["time"].dt.date)
        .groupby(["city", "date"], as_index=False)
        .agg(temp_mean=("temperature_2m", "mean"), temp_min=("temperature_2m", "min"),
             temp_max=("temperature_2m", "max"), rain_mm=("precipitation", "sum"),
             pm25_mean=("pm2_5", "mean"), pm25_max=("pm2_5", "max"))
    )
