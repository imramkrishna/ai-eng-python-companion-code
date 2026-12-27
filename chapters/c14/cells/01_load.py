from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from pulse.aqi import PM25_BREAKPOINTS, pm25_category
from pulse.features import add_calendar_features

pd.set_option("display.width", 88)
pd.set_option("display.max_columns", 12)
pd.set_option("display.precision", 2)

FIG_DIR = Path("figures")
NUMERIC = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "pm2_5",
    "pm10",
]
CITIES = ["Biratnagar", "Bharatpur", "Kathmandu", "Dharan", "Pokhara"]
COLORS = dict(
    zip(CITIES, plt.rcParams["axes.prop_cycle"].by_key()["color"], strict=False)
)

df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
df = add_calendar_features(df).sort_values(["city", "time"], ignore_index=True)

print(df.shape, f"{df.memory_usage(deep=True).sum() / 1e6:.1f} MB")
print(df.dtypes.astype(str).to_string())
print("hours per city:", df.groupby("city")["time"].nunique().unique())
print("duplicate keys:", df.duplicated(["city", "time"]).sum())
print("time steps:", df.groupby("city")["time"].diff().value_counts().to_dict())
