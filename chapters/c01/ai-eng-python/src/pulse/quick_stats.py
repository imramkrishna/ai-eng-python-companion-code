"""Quick PM2.5 statistics, cleaned up after Ruff and mypy reviewed them."""

from collections.abc import Sequence
from pathlib import Path

import pandas as pd


def mean_pm25(values: Sequence[float], default: float = 0.0) -> float:
    """Return the mean of values, or default when there are none."""
    if not values:
        return default
    return sum(values) / len(values)


def load(path: Path, cities: Sequence[str] = ()) -> pd.DataFrame:
    """Read the tidy Pulse CSV, keeping only `cities` (all if empty)."""
    df = pd.read_csv(path)
    if cities:
        df = df[df["city"].isin(cities)]
    return df
