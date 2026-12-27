import numpy as np, pandas as pd, warnings
warnings.simplefilter("always")
pd.set_option("display.width", 88)
s = pd.Series([1.0, np.nan, np.nan, np.nan, np.nan, np.nan, 7.0])
print(s.interpolate(limit=3).tolist())
print(s.interpolate(limit=3, limit_area="inside").tolist())
# replace mixed sentinels on mixed frame
df = pd.DataFrame({"a": [1.0, -999.0, 3.0], "b": ["x", "ERR", "5.2 km/h"], "t": pd.to_datetime(["2025-01-01"]*3)})
print(df.dtypes)
out = df.replace([-999, "ERR"], np.nan)
print(out, out.dtypes, sep="\n")
print(pd.to_numeric(df["b"].str.extract(r"^\s*([-+]?\d+(?:\.\d+)?)", expand=False), errors="coerce"))
ts = pd.to_datetime(pd.Series(["02/01/2025 08:00", "13/01/2025 16:00"]), format="%d/%m/%Y %H:%M")
print(ts, ts.dtype)
loc = ts.dt.tz_localize("Asia/Kathmandu")
print(loc.iloc[0], loc.dt.tz_convert("UTC").iloc[0])
try:
    pd.to_datetime(pd.Series(["02/01/2025 08:00", "13/01/2025 16:00"]))
except Exception as e:
    print(type(e).__name__, e)
print(pd.to_datetime(pd.Series(["02/01/2025 08:00", "03/01/2025 16:00"])).tolist())
print(pd.to_datetime(pd.Series(["02/01/2025 08:00", "03/01/2025 16:00"]), dayfirst=True).tolist())
