from pathlib import Path

from pulse.quick_stats import load, mean_pm25

DATA = Path(__file__).parents[1] / "data" / "pulse_hourly_2025.csv"


def test_mean_pm25() -> None:
    assert mean_pm25([10.0, 20.0]) == 15.0
    assert mean_pm25([], default=-1.0) == -1.0


def test_load_filters_cities() -> None:
    df = load(DATA, cities=["Pokhara"])
    assert set(df["city"]) == {"Pokhara"}
    assert len(df) == 8760
