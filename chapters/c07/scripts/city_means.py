"""Per-city means over a big CSV: whole-file vs chunked reading."""

import resource
import sys
import time
from pathlib import Path

import pandas as pd

COLS = ["city", "temperature_2m", "pm2_5"]


def means_chunked(path: Path, chunksize: int = 50_000) -> pd.DataFrame:
    totals: pd.DataFrame | None = None
    with pd.read_csv(path, usecols=COLS, chunksize=chunksize) as reader:
        for chunk in reader:
            # sums and counts add up across chunks; means do not
            part = chunk.groupby("city").agg(["sum", "count"])
            totals = part if totals is None else totals.add(part, fill_value=0)
    if totals is None:
        raise ValueError(f"{path} has no rows")
    return totals.xs("sum", axis=1, level=1) / totals.xs("count", axis=1, level=1)


STRATEGIES = {
    "naive": lambda p: pd.read_csv(p).groupby("city")[COLS[1:]].mean(),
    "usecols": lambda p: pd.read_csv(p, usecols=COLS).groupby("city").mean(),
    "chunked": means_chunked,
}


def peak_rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # KB on Linux


if __name__ == "__main__":
    mode, path = sys.argv[1], Path(sys.argv[2])
    baseline = peak_rss_mb()
    start = time.perf_counter()
    result = STRATEGIES[mode](path)
    elapsed = time.perf_counter() - start
    print(result.round(2).to_string())
    print(
        f"{mode}: {elapsed:.2f} s, peak RSS {peak_rss_mb():.0f} MB "
        f"(after imports {baseline:.0f} MB)"
    )
