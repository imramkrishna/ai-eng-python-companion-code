"""Lazy, constant-memory stages for streaming the Pulse hourly CSV."""

import csv
import math
from collections import deque
from collections.abc import Iterable, Iterator
from datetime import datetime, timedelta
from itertools import pairwise
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

ONE_HOUR = timedelta(hours=1)


class Sample(NamedTuple):
    """One hourly PM2.5 observation; NaN marks a sensor outage."""

    city: str
    time: datetime
    pm25: float


def read_rows(path: Path) -> Iterator[dict[str, str]]:
    """Yield CSV rows one at a time; the file closes when the stream ends."""
    with path.open(newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def parse(rows: Iterable[dict[str, str]]) -> Iterator[Sample]:
    """Turn raw string rows into typed samples."""
    for row in rows:
        raw = row["pm2_5"]
        yield Sample(
            city=row["city"],
            time=datetime.fromisoformat(row["time"]),
            pm25=float(raw) if raw else math.nan,
        )


def present(samples: Iterable[Sample]) -> Iterator[Sample]:
    """Drop hours without a PM2.5 value."""
    return (s for s in samples if not math.isnan(s.pm25))


def rolling_mean(
    samples: Iterable[Sample], hours: int = 24, min_count: int = 18
) -> Iterator[tuple[Sample, float]]:
    """Yield (sample, mean of the trailing `hours`) for one city's present samples.

    A mean is emitted only when the window holds at least `min_count` values,
    the EPA's 75% completeness rule for 24-hour averages.
    """
    span = timedelta(hours=hours)
    window: deque[Sample] = deque()
    for sample in samples:
        window.append(sample)
        while window[0].time <= sample.time - span:  # expire by time, not count
            window.popleft()
        if len(window) >= min_count:
            yield sample, fmean(s.pm25 for s in window)


def outages(
    samples: Iterable[Sample], min_hours: int = 3
) -> Iterator[tuple[datetime, int]]:
    """Yield (first missing hour, length in hours) for gaps between present samples."""
    for before, after in pairwise(samples):
        missing = (after.time - before.time) // ONE_HOUR - 1
        if missing >= min_hours:
            yield before.time + ONE_HOUR, missing
