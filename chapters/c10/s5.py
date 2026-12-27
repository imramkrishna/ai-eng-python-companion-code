#hide
import pandas as pd
pd.set_option("display.width", 88)
from prep import *
hourly = prepare(pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"]))
#---
hourly.groupby("city")["pm2_5"].mean().round(1)
#---
def p95(s: pd.Series) -> float:
    return s.quantile(0.95)
#---
summary = hourly.groupby(["city", "season"]).agg(
    pm25_mean=("pm2_5", "mean"),
    pm25_p95=("pm2_5", p95),
    hours_unhealthy=("pm25_hi", "sum"),
    valid_hours=("pm2_5", "count"),
)
summary.round(1).head(6)
#---
summary.loc[("Kathmandu", "winter")]
#---
city_month_mean = hourly.groupby(["city", "month"])["pm2_5"].transform("mean")
hourly = hourly.assign(pm25_anomaly=hourly["pm2_5"] - city_month_mean)
hourly.loc[hourly["pm25_anomaly"].idxmax(), ["time", "city", "pm2_5", "pm25_anomaly"]]
#---
len(hourly), len(city_month_mean)
#---
complete = hourly.groupby(["city", "date"]).filter(
    lambda g: g["pm2_5"].notna().sum() >= 18
)
len(hourly) - len(complete)
