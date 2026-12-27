import pandas as pd

from pulse.clean import interpolate_short_gaps

df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
ktm = df[df["city"] == "Kathmandu"].reset_index(drop=True)

naive = ktm["pm2_5"].interpolate(limit=3)  # "at most 3 hours", right?
aware = interpolate_short_gaps(max_hours=3)(ktm)["pm2_5"]

print(f"missing before: {ktm['pm2_5'].isna().sum()}")
print(f"naive limit=3:  {naive.isna().sum()} still missing")
print(f"gap-aware:      {aware.isna().sum()} still missing")
