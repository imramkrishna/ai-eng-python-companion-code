import numpy as np, pandas as pd, warnings
warnings.simplefilter("always")
pd.set_option("display.width", 88)
df = pd.read_csv("../data/pulse_hourly_2025.csv", parse_dates=["time"])
print(df.memory_usage(deep=True)["city"], df["city"].astype("category").memory_usage(deep=True))
ktm = df[df.city == "Kathmandu"].set_index("time")
print(ktm.index.freq, ktm.index.inferred_freq)
d = ktm["pm2_5"].resample("D").agg(["mean", "max", "count"])
print(d.head(3))
print(ktm["pm2_5"].resample("D").mean(min_count=1).head(2) if False else "")
r = ktm["pm2_5"].rolling("24h", min_periods=18).mean()
print(r.head(3))
# groupby apply in pandas 3
g = df.groupby("city", group_keys=False)
try:
    x = g.apply(lambda f: f.head(1))
    print(x.columns.tolist())
except Exception as e:
    print("apply err", e)
import inspect
print(inspect.signature(pd.core.groupby.DataFrameGroupBy.apply))
print(inspect.signature(pd.Series.interpolate))
print(inspect.signature(pd.cut))
