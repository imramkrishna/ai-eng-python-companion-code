import pandas as pd

pd.set_option("display.width", 88)
df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
ktm = df[df["city"] == "Kathmandu"].set_index("time").sort_index()

# 1. Attach the zone, then convert: Nepal is UTC+5:45 all year (no DST).
local = ktm.index.tz_localize("Asia/Kathmandu")
print(local[0], "->", local.tz_convert("UTC")[0])

# 2. Make missing timestamps visible: drop 5 rows, then restore the grid.
holey = ktm.drop(ktm.index[100:105])
grid = holey.asfreq("h")
print(
    len(holey),
    "rows ->",
    len(grid),
    "rows;",
    grid["temperature_2m"].isna().sum(),
    "missing temperatures",
)

# 3. Hourly -> daily, keeping the hour count so thin days are visible.
daily = ktm["pm2_5"].resample("D").agg(["mean", "max", "count"])
print(daily.loc["2025-05-29":"2025-06-01"].round(1))

# 4. Trailing 24-hour mean, by clock time, needing 18 valid hours.
roll = ktm["pm2_5"].rolling("24h", min_periods=18).mean()
print(roll.loc["2025-01-01 16:00":"2025-01-01 18:00"].round(1).to_string())
