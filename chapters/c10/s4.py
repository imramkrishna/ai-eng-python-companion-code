#hide
import pandas as pd
pd.set_option("display.width", 88)
from prep import *
df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
#---
hourly = prepare(df)
hourly[["time", "city", "month", "season", "pm25_hi"]].sample(3, random_state=7)
#---
hourly.nlargest(3, "pm2_5")[["time", "city", "pm2_5"]]
#---
(
    hourly.sort_values(["city", "pm2_5"], ascending=[True, False])
    .groupby("city")
    .head(1)[["city", "time", "pm2_5"]]
)
#---
means = hourly.groupby("city")["pm2_5"].mean().round(1)
means.rank(ascending=False).astype(int).sort_values()
