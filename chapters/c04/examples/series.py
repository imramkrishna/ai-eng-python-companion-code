from collections.abc import Iterable, Iterator
from datetime import datetime, timedelta
from typing import Any, Self


class HourlySeries:
    """Hourly values of one variable (e.g. PM2.5 in one city); None = missing."""

    def __init__(
        self, name: str, start: datetime, values: Iterable[float | None]
    ) -> None:
        self.name = name
        self.start = start
        self._values = list(values)  # composition: the series *has* a list

    @classmethod
    def from_openmeteo(cls, payload: dict[str, Any], variable: str) -> Self:
        hourly = payload["hourly"]
        return cls(
            variable, datetime.fromisoformat(hourly["time"][0]), hourly[variable]
        )

    def __repr__(self) -> str:
        return (
            f"HourlySeries({self.name!r}, start={self.start:%Y-%m-%d %H:%M}, "
            f"n={len(self)})"
        )

    def __len__(self) -> int:
        return len(self._values)

    def __iter__(self) -> Iterator[float | None]:
        return iter(self._values)

    def __getitem__(self, key: int | slice) -> "float | None | HourlySeries":
        if isinstance(key, slice):
            first, _, step = key.indices(len(self))
            if step != 1:
                raise ValueError("HourlySeries slices must have step 1")
            start = self.start + timedelta(hours=first)
            return HourlySeries(self.name, start, self._values[key])
        return self._values[key]

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, HourlySeries):
            return NotImplemented
        mine = (self.name, self.start, self._values)
        return mine == (other.name, other.start, other._values)

    def missing(self) -> int:
        return sum(1 for value in self if value is None)

    def mean(self) -> float | None:
        present = [value for value in self if value is not None]
        return sum(present) / len(present) if present else None
