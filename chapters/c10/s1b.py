#hide
import pandas as pd
pd.set_option("display.width", 88)
df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
#---
jan = pd.Series({"Kathmandu": 87.4, "Pokhara": 50.2, "Dharan": 73.6}, name="pm2_5")
jul = pd.Series({"Dharan": 9.2, "Kathmandu": 9.4, "Biratnagar": 9.2}, name="pm2_5")
jan - jul
#---
jan.sub(jul, fill_value=0)
#---
jan.index
#---
jan.to_numpy()
#---
jan.to_numpy() - jul.to_numpy()
#---
pm = df["pm2_5"]
type(pm), pm.index is df.index
#---
df.iloc[0]
