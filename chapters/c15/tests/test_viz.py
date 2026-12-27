import pandas as pd
import plotly.graph_objects as go
import pytest
from matplotlib.figure import Figure

from pulse import viz


@pytest.fixture(scope="module")
def hourly() -> pd.DataFrame:
    df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
    return df[df["time"] < "2025-03-01"]  # two months keeps the tests fast


@pytest.mark.parametrize(
    "build", [viz.monthly_small_multiples, viz.aqi_days, viz.rain_vs_pm25]
)
def test_static_builders_return_figures(hourly, build):
    before = hourly.copy()
    fig = build(hourly)
    assert isinstance(fig, Figure)
    assert fig.axes, "figure has no axes"
    pd.testing.assert_frame_equal(hourly, before)  # input is not mutated


def test_heatmap_is_hours_by_months(hourly):
    fig = viz.hour_month_heatmap(hourly, "Kathmandu")
    assert fig.axes[0].collections[0].get_array().shape == (24, 2)


def test_trend_has_one_trace_per_city(hourly):
    fig = viz.interactive_trend(hourly)
    assert isinstance(fig, go.Figure)
    assert {t.name for t in fig.data} == set(viz.CITY_COLORS)
