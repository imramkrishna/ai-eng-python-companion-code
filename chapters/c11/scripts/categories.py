import pandas as pd

from pulse.features import AQI_LEVELS

pd.set_option("display.width", 88)
df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])

as_str = df["city"].memory_usage(deep=True)
as_cat = df["city"].astype("category").memory_usage(deep=True)
print(f"city as str: {as_str:,} bytes | as category: {as_cat:,} bytes")

level = pd.cut(
    df["pm2_5"],
    bins=[0, 9.0, 35.4, 55.4, 125.4, 225.4, float("inf")],
    labels=AQI_LEVELS,
    include_lowest=True,
)
print("ordered:", level.cat.ordered, "| codes:", level.cat.codes.head(3).tolist())
known = level.dropna()  # outage hours are unknown, not "clean air"
share = (known >= "Unhealthy").groupby(df["city"]).mean()
print(share.round(3).to_string())
