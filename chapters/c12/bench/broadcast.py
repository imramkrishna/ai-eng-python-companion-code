from pathlib import Path

import numpy as np
import pandas as pd

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")
df = pd.read_csv(CSV, parse_dates=["time"], engine="pyarrow")
ktm = df[df["city"] == "Kathmandu"].set_index("time")["temperature_2m"]
ktm = ktm.interpolate(limit=3)

temps = ktm.to_numpy().reshape(-1, 24)  # one row per day, one column per hour
profile = np.nanmean(temps, axis=0)  # shape (24,): the mean diurnal cycle
anomaly = temps - profile  # (3653, 24) - (24,) broadcasts across every day
print("temps", temps.shape, "| profile", profile.shape, "| anomaly", anomaly.shape)
print("profile 02:00 / 14:00:", profile[[2, 14]].round(1))
day = np.nanargmax(np.nanmean(anomaly, axis=1))
print("warmest day vs its usual hours:", ktm.index[day * 24].date(),
      f"{np.nanmean(anomaly[day]):+.1f} C")
