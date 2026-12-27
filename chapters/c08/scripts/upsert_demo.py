"""Load the full 2025 sample into Postgres twice, then apply a correction."""

import time

import pandas as pd

from pulse.db import make_engine, upsert_readings

engine = make_engine("postgresql+psycopg://postgres:postgres@localhost:5432/c08")
hourly = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])

for attempt in ("first load", "re-run"):
    start = time.perf_counter()
    written = upsert_readings(engine, hourly)
    print(
        f"{attempt:<10} {written:>6} rows written in {time.perf_counter() - start:.2f}s"
    )

# A late correction arrives for three Pokhara hours
fix = hourly[hourly.city == "Pokhara"].head(3)
fix = fix.assign(pm2_5=fix.pm2_5 + 10)
print(f"{'correction':<10} {upsert_readings(engine, fix):>6} rows written")
