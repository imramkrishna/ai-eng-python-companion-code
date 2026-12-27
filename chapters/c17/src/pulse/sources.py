from abc import ABC, abstractmethod
from datetime import date
from pathlib import Path

import pandas as pd

from pulse.ingest import load_city


class DataSource(ABC):
    @abstractmethod
    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame: ...


class OpenMeteoFileSource(DataSource):
    def __init__(self, raw_dir: Path) -> None:
        self.raw_dir = Path(raw_dir)
        self._cache: dict[tuple[str, int], pd.DataFrame] = {}

    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame:
        frames = []
        for year in range(start.year, end.year + 1):
            path = self.raw_dir / f"weather_{city.lower()}_{year}.json"
            if path.exists():
                key = (city, year)
                if key not in self._cache:
                    self._cache[key] = load_city(city, year, self.raw_dir)
                frames.append(self._cache[key])
        if not frames:
            return pd.DataFrame()
        df = pd.concat(frames, ignore_index=True)
        day = df["time"].dt.date
        return df[(day >= start) & (day <= end)].reset_index(drop=True)
