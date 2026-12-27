import csv
import time
from pathlib import Path

import pandas as pd

from pulse.models import Reading

path = Path("data/pulse_hourly_2025.csv")

t0 = time.perf_counter()
with path.open(newline="") as f:
    readings = [Reading.model_validate(row) for row in csv.DictReader(f)]
t1 = time.perf_counter()
frame = pd.read_csv(path, parse_dates=["time"])
t2 = time.perf_counter()

print(f"Pydantic: {len(readings):,} Reading objects in {t1 - t0:.2f} s")
print(f"pandas:   {len(frame):,} rows in one DataFrame in {t2 - t1:.2f} s")
print(sum(r.pm2_5 is None for r in readings), "readings without PM2.5")
