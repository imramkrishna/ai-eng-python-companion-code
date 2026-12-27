"""Data sources: anything that can produce tidy hourly Pulse readings."""

import csv
import json
from abc import ABC, abstractmethod
from collections.abc import Iterable
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
from pydantic import ValidationError

from pulse.models import Reading, get_city

# The tidy schema every source must return, in column order.
TIDY_DTYPES = {
    "time": "datetime64[us]",  # naive local time, Asia/Kathmandu
    "city": "str",
    "temperature_2m": "float64",
    "relative_humidity_2m": "float64",
    "precipitation": "float64",
    "wind_speed_10m": "float64",
    "pm2_5": "float64",
    "pm10": "float64",
}
TIDY_COLUMNS = list(TIDY_DTYPES)


class DataSource(ABC):
    """Base class for every Pulse data source.

    Contract of fetch(): one row per city and hour, columns and dtypes exactly
    TIDY_DTYPES, sorted by time, missing values as NaN, and only rows whose date
    lies in [start, end] (both inclusive).
    """

    @abstractmethod
    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame:
        """Return tidy hourly readings for one city."""

    def fetch_many(self, cities: Iterable[str], start: date, end: date) -> pd.DataFrame:
        """Concrete helper every subclass inherits: fetch several cities."""
        frames = [self.fetch(city, start, end) for city in cities]
        return pd.concat(frames, ignore_index=True)

    @staticmethod
    def _to_tidy(frame: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
        """Enforce the contract: columns, order, date window, sort order."""
        # reindex adds absent columns (as NaN) and drops unexpected ones
        frame = frame.reindex(columns=TIDY_COLUMNS).astype(TIDY_DTYPES)
        first, after_last = pd.Timestamp(start), pd.Timestamp(end + timedelta(days=1))
        frame = frame[(frame["time"] >= first) & (frame["time"] < after_last)]
        frame = frame.drop_duplicates(subset=["city", "time"])
        return frame.sort_values("time").reset_index(drop=True)


class OpenMeteoFileSource(DataSource):
    """Reads saved Open-Meteo responses: raw_dir/{weather,air}_<city>_<year>.json."""

    def __init__(self, raw_dir: Path | str) -> None:
        self.raw_dir = Path(raw_dir)
        if not self.raw_dir.is_dir():
            raise FileNotFoundError(f"raw data directory not found: {self.raw_dir}")
        self._cache: dict[tuple[str, int], pd.DataFrame] = {}

    def __repr__(self) -> str:
        return f"{type(self).__name__}({str(self.raw_dir)!r})"

    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame:
        if end < start:
            raise ValueError(f"end {end} is before start {start}")
        known = get_city(city)  # validates the name and gives canonical spelling
        years = range(start.year, end.year + 1)
        frame = pd.concat([self._load_year(known.slug, y) for y in years])
        frame["city"] = known.name
        return self._to_tidy(frame, start, end)

    def _load_year(self, slug: str, year: int) -> pd.DataFrame:
        key = (slug, year)
        if key not in self._cache:  # parse each file once per source object
            weather = self._read_hourly(self.raw_dir / f"weather_{slug}_{year}.json")
            air = self._read_hourly(self.raw_dir / f"air_{slug}_{year}.json")
            self._cache[key] = weather.merge(air, on="time", how="outer")
        return self._cache[key]

    @staticmethod
    def _read_hourly(path: Path) -> pd.DataFrame:
        if not path.is_file():
            raise FileNotFoundError(f"no Open-Meteo file at {path}")
        payload = json.loads(path.read_text(encoding="utf-8"))
        frame = pd.DataFrame(payload["hourly"])  # dict of equal-length lists
        frame["time"] = pd.to_datetime(frame["time"])
        return frame


class LegacyCSVSource(DataSource):
    """Reads the CSV export of Pulse Labs' old station system."""

    MISSING_MARKERS = frozenset({"", "ERR", "-999", "-999.0"})

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.rejected: list[tuple[int, str]] = []  # (line number, reason)

    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame:
        wanted = get_city(city).name
        records = [
            reading.model_dump(exclude_none=True)
            for reading in self._read_valid()
            if reading.city == wanted
        ]
        return self._to_tidy(pd.DataFrame(records), start, end)

    def _read_valid(self) -> list[Reading]:
        self.rejected = []
        readings: list[Reading] = []
        with self.path.open(newline="", encoding="utf-8") as f:
            # line 1 is the header, so data rows start at line 2
            for line_no, raw in enumerate(csv.DictReader(f), start=2):
                try:
                    readings.append(Reading.model_validate(self._translate(raw)))
                except ValidationError as exc:
                    self.rejected.append((line_no, exc.errors()[0]["msg"]))
                except ValueError as exc:  # e.g. a malformed timestamp
                    self.rejected.append((line_no, str(exc)))
        return readings

    @classmethod
    def _translate(cls, raw: dict[str, str]) -> dict[str, object]:
        """Map one legacy row onto Reading's field names."""

        def clean(value: str) -> str | None:
            value = value.strip()
            return None if value in cls.MISSING_MARKERS else value

        wind = clean(raw["Wind"])
        return {
            "time": datetime.strptime(raw["Timestamp"], "%d/%m/%Y %H:%M"),
            "city": raw["City Name"],
            "temperature_2m": clean(raw["Temp (C)"]),
            "pm2_5": clean(raw["PM2.5"]),
            "wind_speed_10m": wind.removesuffix("km/h").strip() if wind else None,
        }
