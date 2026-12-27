"""Parse and validate the legacy station export with pulse.units."""

import csv
from pathlib import Path

from pulse.units import (
    RawReading,
    normalize_city,
    parse_value,
    parse_wind_kmh,
    validate_reading,
)

LEGACY_CSV = Path("data/raw/legacy_readings.csv")


def parse_row(row: dict[str, str]) -> RawReading:
    """Convert one row of the legacy export into canonical units."""
    return {
        "city": normalize_city(row["City Name"]),
        "temperature_2m": parse_value(row["Temp (C)"]),
        "pm2_5": parse_value(row["PM2.5"]),
        "wind_speed_10m": parse_wind_kmh(row["Wind"]),
    }


def main() -> None:
    seen: set[tuple[str, str]] = set()  # (city, timestamp) pairs already kept
    readings: list[RawReading] = []
    duplicates = 0
    with LEGACY_CSV.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            reading = parse_row(row)
            key = (reading["city"], row["Timestamp"])
            if key in seen:
                duplicates += 1
                continue
            seen.add(key)
            readings.append(reading)

    problems: list[str] = []
    clean = 0
    for reading in readings:
        found = validate_reading(reading)
        if not found:  # truthiness is the right test for "empty list"
            clean += 1
        problems.extend(found)
    cities = sorted({r["city"] for r in readings})

    print(f"rows kept: {len(readings)}  duplicates skipped: {duplicates}")
    print(f"cities: {', '.join(cities)}")
    print(f"clean readings: {clean} ({clean / len(readings):.1%})")
    print(f"problems: {len(problems)}, for example:")
    for message in problems[:4]:
        print(f"  - {message}")


if __name__ == "__main__":
    main()
