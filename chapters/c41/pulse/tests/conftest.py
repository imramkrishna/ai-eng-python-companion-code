"""Fixtures shared by every test module under tests/."""

from collections.abc import Callable
from pathlib import Path

import pandas as pd
import pytest

DATA_DIR = Path(__file__).parents[1] / "data"
HourlyFactory = Callable[..., pd.DataFrame]


@pytest.fixture(scope="session")  # stateless, so one instance can serve every test
def make_hourly() -> HourlyFactory:
    """Factory: build a one-city hourly frame from a list of PM2.5 values."""

    def _make(
        pm25: list[float | None], city: str = "Kathmandu", start: str = "2025-01-01"
    ) -> pd.DataFrame:
        time = pd.date_range(start, periods=len(pm25), freq="h")
        values = pd.array(pm25, dtype="float64")  # None -> NaN
        return pd.DataFrame({"time": time, "city": city, "pm2_5": values})

    return _make


@pytest.fixture(scope="session")
def pulse_2025() -> pd.DataFrame:
    """The full synthetic 2025 table, read once per test session (about 0.1 s)."""
    return pd.read_csv(DATA_DIR / "pulse_hourly_2025.csv", parse_dates=["time"])

