from pathlib import Path

import pandas as pd

from pulse.perf import memory_report, optimize_dtypes

pd.set_option("display.width", 88)
raw = pd.read_csv(Path("bigdata/pulse_hourly_2016_2025.csv"), parse_dates=["time"])
small = optimize_dtypes(raw)
print(memory_report(raw, small))
saved = 1 - small.memory_usage(deep=True).sum() / raw.memory_usage(deep=True).sum()
print(f"saved {saved:.0%}")
