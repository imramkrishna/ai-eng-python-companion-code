"""Answer two questions about the Pulse CSV with the collections module."""

import csv
from collections import Counter, deque
from pathlib import Path
from statistics import fmean

CSV_PATH = Path("data/pulse_hourly_2025.csv")

with CSV_PATH.open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))  # fine for 43,800 rows; Section 6 streams

# 1. Counter: how many hours of PM2.5 is each city missing?
missing = Counter(row["city"] for row in rows if not row["pm2_5"])
print("Missing PM2.5 hours:", missing.most_common(3))
print("Total missing:", missing.total())

# 2. deque(maxlen=24): the worst 24-hour PM2.5 window in Kathmandu
window: deque[float] = deque(maxlen=24)  # old values fall off the left
worst = 0.0
for row in rows:
    if row["city"] == "Kathmandu" and row["pm2_5"]:
        window.append(float(row["pm2_5"]))
        if len(window) == window.maxlen:
            worst = max(worst, fmean(window))
print(f"Worst 24-value mean in Kathmandu: {worst:.1f} µg/m³")
