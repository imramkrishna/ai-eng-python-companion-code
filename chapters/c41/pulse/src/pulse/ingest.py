"""Read Open-Meteo JSON files into the tidy Pulse schema."""

import json
from pathlib import Path

import pandas as pd

TIDY_COLUMNS = [
    "time",
    "city",
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "pm2_5",
    "pm10",
]
TIME_FORMAT = "%Y-%m-%dT%H:%M"  # Open-Meteo's local, minute-precision timestamps


def read_openmeteo(path: str | Path) -> pd.DataFrame:
    """Read one Open-Meteo hourly JSON file into a DataFrame, one row per hour."""
    path = Path(path)
    with path.open(encoding="utf-8") as f:
        payload = json.load(f)
    try:
        hourly: dict[str, list] = payload["hourly"]
        hourly["time"]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"{path.name}: not an Open-Meteo hourly payload") from exc

    lengths = {name: len(values) for name, values in hourly.items()}
    if len(set(lengths.values())) != 1:
        raise ValueError(f"{path.name}: hourly arrays differ in length: {lengths}")

    df = pd.DataFrame(hourly)
    df["time"] = pd.to_datetime(df["time"], format=TIME_FORMAT)
    values = df.columns.drop("time")
    # JSON null arrives as None; to_numeric turns all-None columns into float NaN too
    df[values] = df[values].apply(pd.to_numeric)
    if df["time"].duplicated().any():
        raise ValueError(f"{path.name}: duplicate timestamps")
    return df


def load_city(city: str, year: int, raw_dir: str | Path) -> pd.DataFrame:
    """Merge the weather and air-quality files of one city-year into tidy rows."""
    raw_dir = Path(raw_dir)
    slug = city.strip().lower()
    weather = read_openmeteo(raw_dir / f"weather_{slug}_{year}.json")
    air = read_openmeteo(raw_dir / f"air_{slug}_{year}.json")
    df = weather.merge(air, on="time", how="outer", validate="one_to_one")
    df["city"] = slug.title()
    return df[TIDY_COLUMNS]


def load_all(
    raw_dir: str | Path, year: int, cities: list[str] | None = None
) -> pd.DataFrame:
    """Load every city for one year; cities default to those found on disk."""
    raw_dir = Path(raw_dir)
    if cities is None:
        found = raw_dir.glob(f"weather_*_{year}.json")
        cities = sorted(p.stem.split("_")[1] for p in found)
    if not cities:
        raise FileNotFoundError(f"no weather files for {year} in {raw_dir}")
    frames = [load_city(city, year, raw_dir) for city in cities]
    return pd.concat(frames, ignore_index=True)
