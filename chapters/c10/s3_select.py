#hide
import pandas as pd
pd.set_option("display.width", 88)
df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
#---
ktm = df[df["city"] == "Kathmandu"].set_index("time")
ktm.loc["2025-01-15 07:00":"2025-01-15 09:00", ["temperature_2m", "pm2_5"]]
#---
ktm.iloc[0:2, [1, 5]]
#---
ktm.loc["2025-12"].shape
#---
ktm["pm2_5"].idxmax(), ktm["pm2_5"].max()
#---
mask = (df["pm2_5"] > 55.4) & df["city"].isin(["Kathmandu", "Pokhara"])
df.loc[mask, "city"].value_counts()
#---
df[df["pm2_5"] > 55.4 and df["city"] == "Pokhara"]
#---
limit, cities = 55.4, ["Kathmandu", "Pokhara"]
df.query("pm2_5 > @limit and city in @cities")["city"].value_counts()
#---
df.loc[df["pm2_5"].between(9.1, 35.4), "pm2_5"].count()
