#hide
import pandas as pd
pd.set_option("display.width", 88)
df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
#---
df["city"].dtype
#---
df["city"].memory_usage(deep=True), df["city"].astype(object).memory_usage(deep=True)
#---
cities = pd.Series(["Dharan", None, "pokhara "])
cities
#---
cities.str.strip().str.title()
#---
cities.iloc[1] = 42
