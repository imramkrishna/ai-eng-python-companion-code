from datetime import date
from typing import Protocol

import pandas as pd


class SupportsFetch(Protocol):
    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame: ...


class FrameSource:  # note: no base class at all
    def __init__(self, frame: pd.DataFrame) -> None:
        self.frame = frame

    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame:
        return self.frame[self.frame["city"] == city]


class TodaySource:
    def fetch(self, city: str) -> pd.DataFrame:  # wrong signature
        return pd.DataFrame()


def row_count(source: SupportsFetch, city: str) -> int:
    return len(source.fetch(city, date(2025, 1, 1), date(2025, 1, 31)))


frame = pd.DataFrame({"city": ["Pokhara", "Pokhara", "Dharan"]})
print(row_count(FrameSource(frame), "Pokhara"))
print(row_count(TodaySource(), "Pokhara"))
