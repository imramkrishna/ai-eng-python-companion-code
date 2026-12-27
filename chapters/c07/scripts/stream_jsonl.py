"""Stream a (possibly gzipped) JSON Lines file without loading it into memory."""

import gzip
import json
import resource
import sys
import time
from collections import Counter
from collections.abc import Iterable, Iterator
from itertools import batched, islice
from pathlib import Path
from typing import Any, TextIO

UNHEALTHY_PM25 = 55.5  # EPA 2024: "Unhealthy" starts at 55.5 µg/m³


def open_text(path: Path) -> TextIO:
    """Open plain or gzip-compressed text transparently, always as UTF-8."""
    if path.suffix == ".gz":
        return gzip.open(path, mode="rt", encoding="utf-8")
    return path.open(encoding="utf-8")


def iter_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    with open_text(path) as f:
        for lineno, line in enumerate(f, start=1):
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path.name}:{lineno}: {exc.msg}") from exc


def unhealthy(records: Iterable[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    for rec in records:
        if (rec["pm2_5"] or 0) >= UNHEALTHY_PM25:  # null -> None -> 0
            yield rec


if __name__ == "__main__":
    path = Path(sys.argv[1])
    start = time.perf_counter()
    records = iter_jsonl(path)  # nothing has been read yet
    per_city = Counter(rec["city"] for rec in unhealthy(records))
    elapsed = time.perf_counter() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    for city, hours in per_city.most_common():
        print(f"{city:<11} {hours:>6,} unhealthy hours")
    print(f"{elapsed:.2f} s, peak RSS {peak:.0f} MB")
    # batched() regroups a stream into tuples, e.g. for bulk database inserts
    print([len(batch) for batch in islice(batched(iter_jsonl(path), 5_000), 3)])
