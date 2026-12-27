"""Write the 10-year Pulse table in several formats and time reading it back."""

import time
from collections.abc import Callable
from pathlib import Path

import pandas as pd

OUT = Path("bigdata/formats")
TWO_COLS = ["city", "pm2_5"]


def read(path: Path, columns: list[str] | None = None) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return pd.read_parquet(path, columns=columns)
    if ".jsonl" in path.suffixes:
        df = pd.read_json(path, lines=True)  # JSON cannot skip columns
        return df[columns] if columns else df
    if columns:
        return pd.read_csv(path, usecols=columns)
    return pd.read_csv(path, parse_dates=["time"])


def best_of(fn: Callable[..., object], *args: object, repeat: int = 3) -> float:
    """Fastest of several runs: the one least disturbed by other processes."""
    timings = []
    for _ in range(repeat):
        start = time.perf_counter()
        fn(*args)
        timings.append(time.perf_counter() - start)
    return min(timings)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv("bigdata/pulse_hourly_2016_2025.csv", parse_dates=["time"])
    df.to_csv(OUT / "pulse.csv", index=False)
    df.to_csv(OUT / "pulse.csv.gz", index=False)  # gzip inferred from the suffix
    df.to_json(OUT / "pulse.jsonl.gz", orient="records", lines=True, date_format="iso")
    df.to_parquet(OUT / "pulse.snappy.parquet", compression="snappy")
    df.to_parquet(OUT / "pulse.zstd.parquet", compression="zstd")
    rows = [
        {
            "file": path.name,
            "size_mb": path.stat().st_size / 1e6,
            "read_all_s": best_of(read, path),
            "read_2_cols_s": best_of(read, path, TWO_COLS),
        }
        for path in sorted(OUT.glob("pulse.*"))
    ]
    report = pd.DataFrame(rows).set_index("file")
    report.to_csv(OUT / "report.csv")
    print(report.round(3).to_string())


if __name__ == "__main__":
    main()
