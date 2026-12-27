#hide
import pandas as pd
pd.set_option("display.width", 88)
from prep import *
hourly = prepare(pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"]))
#---
ts = hourly.sort_values(["city", "time"]).set_index("time")
roll = ts.groupby("city")["pm2_5"].rolling("24h", min_periods=18).mean()
roll.head(3)
#---
roll.loc["Kathmandu"].loc["2025-01-02 00:00":"2025-01-02 02:00"].round(1)
#---
idx = roll.groupby(level="city").idxmax()
worst = (
    roll.loc[idx.to_list()]
    .reset_index(name="pm25_24h")
    .rename(columns={"time": "end"})
    .assign(start=lambda d: d["end"] - pd.Timedelta(hours=23))
    .sort_values("pm25_24h", ascending=False)
)
worst[["city", "start", "end", "pm25_24h"]].round({"pm25_24h": 1})
#---
pkr = ts.loc[ts["city"] == "Pokhara", "pm2_5"]
pkr.expanding().max().resample("MS").last().head(3)
#---
ktm = ts.loc[ts["city"] == "Kathmandu", "pm2_5"]
smooth = ktm.ewm(halflife="6h", times=ktm.index).mean()
both = pd.DataFrame({"raw": ktm, "ewm": smooth})
both.loc["2025-01-08 18:00":"2025-01-08 21:00"].round(1)
#---
jumps = ts.assign(change=ts.groupby("city")["pm2_5"].diff())
jumps.nlargest(3, "change")[["city", "pm2_5", "change"]]
#---
monthly = hourly.pivot_table(index="month", columns="city", values="pm2_5")
monthly["Kathmandu"].pct_change().round(2).loc[[10, 11, 12]]
