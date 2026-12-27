#hide
import pandas as pd
pd.set_option("display.width", 88)
from prep import *
hourly = prepare(pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"]))
#---
stations = pd.read_excel("data/raw/stations.xlsx", sheet_name="stations")
stations[["city", "province", "district", "elevation_m"]]
#---
enriched = hourly.merge(
    stations[["city", "province", "elevation_m"]],
    on="city",
    how="left",
    validate="many_to_one",
    indicator=True,
)
enriched.shape, enriched["_merge"].value_counts().to_dict()
#---
dup = pd.concat([stations, stations.tail(1)])
hourly.merge(dup, on="city", validate="many_to_one")
#---
hourly.merge(dup, on="city").shape
#---
partial = stations[stations["city"] != "Dharan"]
extra = pd.DataFrame({"city": ["Janakpur"], "province": ["Madhesh"]})
lookup = pd.concat([partial, extra], ignore_index=True)
#---
for how in ["inner", "left", "right", "outer"]:
    m = hourly.merge(lookup, on="city", how=how, indicator=True)
    print(f"{how:>5}: {len(m):>6} rows", m["_merge"].value_counts().to_dict())
#---
(
    enriched.query("season == 'winter'")
    .groupby("province")
    .agg(pm25_mean=("pm2_5", "mean"), cities=("city", "nunique"))
    .sort_values("pm25_mean", ascending=False)
    .round(1)
)
#---
meta = stations.set_index("city")[["province", "elevation_m"]]
daily = hourly.groupby(["city", "date"], as_index=False)["pm2_5"].mean()
daily.join(meta, on="city").head(3)
#---
parts = {c: g for c, g in hourly.groupby("city")}
stacked = pd.concat(parts, names=["source", "row"])
stacked.index[:2].tolist()
#---
side = pd.concat(
    [g.set_index("time")["pm2_5"].rename(c) for c, g in hourly.groupby("city")],
    axis=1,
)
side.loc["2025-01-07 06:00":"2025-01-07 08:00"]
