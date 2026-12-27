import json
from pathlib import Path

import pandas as pd


def read_openmeteo(path: Path) -> pd.DataFrame:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    df = pd.DataFrame(payload["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    return df


def load_city(city: str, year: int, raw_dir: Path) -> pd.DataFrame:
    slug = city.lower()
    w = read_openmeteo(Path(raw_dir) / f"weather_{slug}_{year}.json")
    a = read_openmeteo(Path(raw_dir) / f"air_{slug}_{year}.json")
    df = w.merge(a, on="time", how="outer").assign(city=city)
    return df[["time", "city", *[c for c in df.columns if c not in ("time", "city")]]]


def load_all(raw_dir: Path, year: int, cities: list[str]) -> pd.DataFrame:
    return pd.concat([load_city(c, year, raw_dir) for c in cities], ignore_index=True)
