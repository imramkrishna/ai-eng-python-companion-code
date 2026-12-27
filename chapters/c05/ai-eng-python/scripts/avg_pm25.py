"""Quick report: mean PM2.5 per city from the raw Open-Meteo files."""

import json
from pathlib import Path

RAW_DIR = Path("data/raw/openmeteo")


def mean(values: list[float | None]) -> float:
    present = [v for v in values if v is not None]  # Open-Meteo uses null for gaps
    if not present:
        raise ValueError("no non-null values to average")
    return sum(present) / len(present)


def city_mean(path: Path, variable: str) -> float:
    hourly = json.loads(path.read_text(encoding="utf-8"))["hourly"]
    return mean(hourly[variable])


if __name__ == "__main__":
    for path in sorted(RAW_DIR.glob("air_*_2025.json")):
        print(f"{path.stem:22} {city_mean(path, 'pm2_5'):6.1f}")
