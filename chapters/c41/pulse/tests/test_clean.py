import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from pulse.clean import READINGS_SCHEMA, default_pipeline, interpolate_short_gaps


def test_short_gaps_filled_long_gaps_kept(make_hourly) -> None:
    df = make_hourly([10, None, None, 40] + [50] + [None] * 4 + [90])
    out = interpolate_short_gaps(max_hours=3)(df)
    expected = make_hourly([10, 20, 30, 40] + [50] + [None] * 4 + [90])
    assert_frame_equal(out, expected)


@pytest.mark.data
def test_full_year_passes_schema(pulse_2025: pd.DataFrame) -> None:
    clean = default_pipeline().run(pulse_2025)
    READINGS_SCHEMA.validate(clean)
    assert len(clean) == 43_800
    nulls = clean[["temperature_2m", "pm2_5"]].isna().sum()
    # Temperature gaps are short and get filled; PM2.5 outages (3-48 h) mostly not.
    assert nulls.to_dict() == {"temperature_2m": 0, "pm2_5": 706}
