"""Measure before you optimize: timing, memory and dtype helpers for Pulse."""

import gc
import statistics
import time
import timeit
import tracemalloc
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import pandas as pd


@contextmanager
def timer(label: str) -> Iterator[None]:
    """Print the wall-clock time of the enclosed block."""
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        print(f"{label}: {elapsed * 1000:,.1f} ms")


@dataclass(frozen=True)
class BenchResult:
    label: str
    best: float  # seconds per call, fastest run
    median: float  # seconds per call, typical run
    runs: int

    def __str__(self) -> str:
        return (
            f"{self.label:<22} best {self.best * 1000:>9,.2f} ms"
            f"   median {self.median * 1000:>9,.2f} ms  ({self.runs} runs)"
        )


def bench(
    fn: Callable[[], Any], *, label: str = "", repeat: int = 5, number: int = 1
) -> BenchResult:
    """Time fn() `repeat` times, each run calling it `number` times."""
    timer_ = timeit.Timer(fn)
    timer_.timeit(number=1)  # warm-up: caches, lazy imports, page faults
    totals = timer_.repeat(repeat=repeat, number=number)
    per_call = [t / number for t in totals]
    return BenchResult(label, min(per_call), statistics.median(per_call), repeat)


def peak_memory(fn: Callable[[], Any]) -> tuple[Any, int]:
    """Run fn() and return (result, peak bytes allocated while it ran)."""
    gc.collect()
    tracemalloc.start()
    try:
        result = fn()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, peak


def optimize_dtypes(df: pd.DataFrame, max_card_ratio: float = 0.05) -> pd.DataFrame:
    """Return a copy of df using the smallest safe dtype for each column."""
    out = {}
    for name, col in df.items():
        if pd.api.types.is_float_dtype(col):
            out[name] = pd.to_numeric(col, downcast="float")
        elif pd.api.types.is_integer_dtype(col):
            kind = "unsigned" if col.min() >= 0 else "integer"
            out[name] = pd.to_numeric(col, downcast=kind)
        elif pd.api.types.is_string_dtype(col):
            # low-cardinality text becomes a category: small int codes + lookup
            if col.nunique() / max(len(col), 1) <= max_card_ratio:
                out[name] = col.astype("category")
            else:
                out[name] = col
        else:
            out[name] = col
    return pd.DataFrame(out, index=df.index)


def memory_report(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    """Per-column dtypes and megabytes, before and after."""
    report = pd.DataFrame(
        {
            "before": before.dtypes.astype(str),
            "after": after.dtypes.astype(str),
            "MB_before": before.memory_usage(deep=True, index=False) / 1e6,
            "MB_after": after.memory_usage(deep=True, index=False) / 1e6,
        }
    )
    report.loc["TOTAL"] = ["", "", report["MB_before"].sum(), report["MB_after"].sum()]
    return report.round(2)
