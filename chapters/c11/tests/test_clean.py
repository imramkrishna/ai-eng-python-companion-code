import numpy as np
import pandas as pd
import pytest

from pulse.aqi import pm25_category
from pulse.clean import (
    CleaningError,
    CleaningPipeline,
    Step,
    clip_outliers,
    coerce_numeric,
    default_pipeline,
    interpolate_short_gaps,
    replace_sentinels,
)
from pulse.features import add_calendar_features, aqi_levels, daily_summary


def hourly(values: list[float | None], city: str = "Kathmandu") -> pd.DataFrame:
    time = pd.date_range("2025-01-01", periods=len(values), freq="h")
    return pd.DataFrame({"time": time, "city": city, "pm2_5": values})


def test_short_gap_is_filled_long_gap_is_not():
    df = hourly([10, None, None, 40, 50] + [None] * 5 + [100])
    out = interpolate_short_gaps(max_hours=3)(df)
    assert out["pm2_5"].tolist()[:4] == [10, 20, 30, 40]
    assert out["pm2_5"].iloc[5:10].isna().all()


def test_gap_length_counts_missing_rows():
    # hour 2 is NaN and hours 3-4 have no row at all: a 3-hour hole
    df = hourly([10, 20, None, 40, 50, 60]).drop(index=[3, 4])
    assert interpolate_short_gaps(max_hours=2)(df)["pm2_5"].isna().sum() == 1
    assert interpolate_short_gaps(max_hours=3)(df)["pm2_5"].isna().sum() == 0


def test_sentinels_and_units_become_floats():
    df = pd.DataFrame(
        {
            "time": pd.to_datetime(["2025-01-01"] * 3),
            "city": "Dharan",
            "temperature_2m": [12.5, -999, 14.0],
            "wind_speed_10m": ["5.2 km/h", "ERR", "7 km/h"],
        }
    )
    out = coerce_numeric()(replace_sentinels()(df))
    assert out["temperature_2m"].isna().tolist() == [False, True, False]
    assert out["wind_speed_10m"].tolist()[::2] == [5.2, 7.0]
    assert out["wind_speed_10m"].dtype == "float64"


@pytest.mark.parametrize(("mode", "expected"), [("clip", 0.0), ("null", None)])
def test_clip_outliers_modes(mode, expected):
    value = clip_outliers(mode=mode)(hourly([-4.0]))["pm2_5"].iloc[0]
    assert value == expected if expected is not None else np.isnan(value)


def test_pipeline_reports_and_does_not_mutate_input():
    df = pd.concat([hourly([1.0, -999, 3.0])] * 2, ignore_index=True)
    before = df.copy()
    pipe = default_pipeline()
    out = pipe.run(df)
    pd.testing.assert_frame_equal(df, before)
    report = pipe.report_frame()
    assert report.loc["drop_duplicates", "rows_out"] == 3
    assert out["pm2_5"].tolist() == [1.0, 2.0, 3.0]


def test_failing_step_is_named():
    def boom(df: pd.DataFrame) -> pd.DataFrame:
        raise ValueError("bad")

    with pytest.raises(CleaningError, match="'boom'"):
        CleaningPipeline([Step("boom", boom)]).run(hourly([1.0]))


def test_seasons_follow_nepali_calendar():
    df = pd.DataFrame(
        {
            "time": pd.to_datetime(
                ["2025-12-15", "2025-03-01", "2025-09-30", "2025-11-30"]
            )
        }
    )
    seasons = add_calendar_features(df)["season"].tolist()
    assert seasons == ["winter", "pre-monsoon", "monsoon", "post-monsoon"]


def test_vectorized_aqi_matches_chapter_3():
    values = pd.Series([0.0, 9.0, 9.1, 35.4, 35.5, 55.5, 125.4, 225.5, 600.0])
    expected = [pm25_category(v) for v in values]
    assert aqi_levels(values).astype(str).tolist() == expected


def test_daily_summary_drops_thin_days():
    df = hourly([50.0] * 17 + [None] * 7)
    df["temperature_2m"] = 10.0
    df["precipitation"] = 0.0
    row = daily_summary(df).iloc[0]
    assert np.isnan(row["pm25_mean"]) and row["temp_mean"] == 10.0
