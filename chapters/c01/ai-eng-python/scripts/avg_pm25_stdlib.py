"""Average PM2.5 per city using only the standard library."""

import csv
from collections import defaultdict
from pathlib import Path

CSV_PATH = Path("data/pulse_hourly_2025.csv")


def main() -> None:
    readings: defaultdict[str, list[float]] = defaultdict(list)
    with CSV_PATH.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["pm2_5"]:  # empty string means a sensor outage
                readings[row["city"]].append(float(row["pm2_5"]))

    for city, values in sorted(readings.items()):
        print(f"{city:<11} {sum(values) / len(values):5.1f} µg/m³")


if __name__ == "__main__":
    main()
