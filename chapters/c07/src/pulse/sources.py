"""Data sources that all return the tidy Pulse schema."""

from abc import ABC, abstractmethod
from datetime import date
from pathlib import Path

import pandas as pd

from pulse.ingest import load_city


class DataSource(ABC):
    @abstractmethod
    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame: ...


class OpenMeteoFileSource(DataSource):
    """Read Open-Meteo JSON files saved on disk, one weather + air file per year."""

    def __init__(self, raw_dir: str | Path) -> None:
        self.raw_dir = Path(raw_dir)

    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame:
        frames = [
            load_city(city, year, self.raw_dir)
            for year in range(start.year, end.year + 1)
        ]
        df = pd.concat(frames, ignore_index=True)
        day = df["time"].dt.date
        return df[(day >= start) & (day <= end)].reset_index(drop=True)
