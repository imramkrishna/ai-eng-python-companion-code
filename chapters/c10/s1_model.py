import pandas as pd
#---
pd.set_option("display.width", 88)
pd.set_option("display.max_columns", 8)
#---
df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
#---
df.shape
#---
df.head(3)
#---
df.dtypes
