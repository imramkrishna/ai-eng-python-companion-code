"""Stream the Pulse CSV once and report each city's worst 24-hour PM2.5."""

import sys
import tracemalloc
from collections.abc import Callable, Iterator
from itertools import groupby
from operator import attrgetter, itemgetter
from pathlib import Path

from pulse.stream import Sample, parse, present, read_rows, rolling_mean


def worst_windows(path: Path) -> Iterator[tuple[str, Sample, float]]:
    samples = present(parse(read_rows(path)))  # nothing has been read yet
    for city, city_samples in groupby(samples, key=attrgetter("city")):
        sample, mean = max(rolling_mean(city_samples), key=itemgetter(1))
        yield city, sample, mean


def peak_mib(action: Callable[[], object]) -> float:
    """Run `action`; return the peak memory Python allocated meanwhile."""
    tracemalloc.start()
    try:
        action()
        return tracemalloc.get_traced_memory()[1] / 2**20
    finally:
        tracemalloc.stop()


if __name__ == "__main__":
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/pulse_hourly_2025.csv")
    for city, sample, mean in worst_windows(path):
        print(f"{city:<11} {mean:6.1f} µg/m³ (24 h ending {sample.time:%b %d %H:%M})")
    streamed = peak_mib(lambda: list(worst_windows(path)))
    loaded = peak_mib(lambda: list(parse(read_rows(path))))
    print(f"peak memory: streamed {streamed:.2f} MiB, as a list {loaded:.2f} MiB")
