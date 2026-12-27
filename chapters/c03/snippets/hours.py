from datetime import datetime, timedelta
from typing import Self

ONE_HOUR = timedelta(hours=1)


class HourIterator:
    """Yield each hour in [start, end) — an iterator, so it is single-use."""

    def __init__(self, start: datetime, end: datetime) -> None:
        self._current = start
        self._end = end

    def __iter__(self) -> Self:
        return self  # an iterator is its own iterable

    def __next__(self) -> datetime:
        if self._current >= self._end:
            raise StopIteration  # the protocol's "no more items" signal
        value = self._current
        self._current += ONE_HOUR
        return value


class HourRange:
    """A reusable iterable: every for-loop gets a fresh HourIterator."""

    def __init__(self, start: datetime, end: datetime) -> None:
        self.start = start
        self.end = end

    def __iter__(self) -> HourIterator:
        return HourIterator(self.start, self.end)
