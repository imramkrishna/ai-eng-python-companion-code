import csv
from pathlib import Path

CSV_PATH = Path("data/pulse_hourly_2025.csv")


def to_float(cell: str) -> float | None:
    """Convert a CSV cell to float; an empty cell means 'no reading'."""
    return float(cell) if cell else None


naive = careful = 0
with CSV_PATH.open(newline="") as f:
    for row in csv.DictReader(f):
        rain = to_float(row["precipitation"])
        if not rain:  # bug: 0.0 mm (a dry hour) is falsy too
            naive += 1
        if rain is None:  # correct: only cells that were really empty
            careful += 1

print(f"flagged by 'if not rain':    {naive:>6,}")
print(f"flagged by 'rain is None':   {careful:>6,}")
