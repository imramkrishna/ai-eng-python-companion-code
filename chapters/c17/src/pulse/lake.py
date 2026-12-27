"""File-based storage zones for Pulse: immutable raw JSON and staged Parquet."""

import json
import os
import shutil
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd


def land_raw_json(
    payload: dict, root: Path, *, source: str, day: date, name: str
) -> Path:
    """Write an API response once; never overwrite what a source told us."""
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    path = Path(root) / f"source={source}" / f"date={day}" / f"{name}_{stamp}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as fh:  # "x" fails if the file exists
        json.dump(payload, fh)
    return path


def write_partition(df: pd.DataFrame, root: Path, **keys: object) -> Path:
    """Atomically replace one Hive-style partition, e.g. date=2025-03-01/."""
    part_dir = Path(root).joinpath(*(f"{k}={v}" for k, v in keys.items()))
    part_dir.mkdir(parents=True, exist_ok=True)
    final = part_dir / "part-0.parquet"
    tmp = part_dir / f".part-0.parquet.{os.getpid()}.tmp"
    df.to_parquet(tmp, index=False)
    os.replace(tmp, final)  # atomic on POSIX: readers see old or new, never half
    return final


def prune_partitions(root: Path, key: str, older_than: date) -> list[Path]:
    """Delete partitions named key=YYYY-MM-DD that are older than a cutoff."""
    removed = []
    for part in sorted(Path(root).glob(f"**/{key}=*")):
        if date.fromisoformat(part.name.split("=", 1)[1]) < older_than:
            shutil.rmtree(part)
            removed.append(part)
    return removed
