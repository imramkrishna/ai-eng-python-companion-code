from pathlib import Path

import pandas as pd
import pyarrow as pa

from pulse.perf import bench, peak_memory, timer

CSV = Path("bigdata/pulse_hourly_2016_2025.csv")

with timer("load 10 years"):
    df = pd.read_csv(CSV, parse_dates=["time"])

print(bench(lambda: df.groupby("city")["pm2_5"].mean(), label="groupby mean"))

_, peak = peak_memory(lambda: len(pd.read_csv(CSV, parse_dates=["time"])))
print(f"tracemalloc peak during read_csv: {peak / 1e6:.1f} MB")
print(f"memory_usage(deep=True):          {df.memory_usage(deep=True).sum() / 1e6:.1f}")
print(f"Arrow memory pool:                {pa.total_allocated_bytes() / 1e6:.1f} MB")
