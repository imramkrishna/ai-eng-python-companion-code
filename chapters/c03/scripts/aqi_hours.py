"""Count hours per AQI category for each city, streaming the Pulse CSV."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from pulse.aqi import CATEGORIES, pm25_category
from pulse.stream import parse, present, read_rows

SHORT = {"Unhealthy for Sensitive Groups": "USG", "Very Unhealthy": "V.Unh."}


def category_hours(path: Path) -> dict[str, Counter[str]]:
    hours: defaultdict[str, Counter[str]] = defaultdict(Counter)
    for sample in present(parse(read_rows(path))):
        hours[sample.city][pm25_category(sample.pm25)] += 1
    return hours


def main(path: Path) -> None:
    hours = category_hours(path)
    labels = [SHORT.get(name, name) for name in CATEGORIES]
    print(f"{'City':<11}" + "".join(f"{label:>10}" for label in labels) + "  Total")
    for city, counts in hours.items():
        cells = "".join(f"{counts[name]:>10,}" for name in CATEGORIES)
        print(f"{city:<11}{cells}  {counts.total():,}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "data/pulse_hourly_2025.csv"))
