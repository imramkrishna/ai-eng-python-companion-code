import math

import pandas as pd
from hypothesis import given
from hypothesis import strategies as st

from pulse.clean import default_pipeline, interpolate_short_gaps

MAX_HOURS = 3
reading = st.none() | st.floats(min_value=0, max_value=1000, allow_nan=False)
series = st.lists(reading, min_size=1, max_size=48)


def gap_info(values: list[float | None]) -> list[tuple[int, bool]]:
    """For each position: (length of the run of Nones it sits in, interior?)."""
    info, i = [], 0
    while i < len(values):
        j = i
        while j < len(values) and values[j] is None:
            j += 1
        if j == i:  # an observed value
            info.append((0, True))
            i += 1
            continue
        interior = i > 0 and j < len(values)
        info.extend([(j - i, interior)] * (j - i))
        i = j
    return info


@given(series)
def test_only_short_interior_gaps_are_filled(make_hourly, values) -> None:
    out = interpolate_short_gaps(max_hours=MAX_HOURS)(make_hourly(values))
    for before, after, (gap, interior) in zip(
        values, out["pm2_5"], gap_info(values), strict=True
    ):
        if before is not None:
            assert after == before  # observed readings are never touched
        else:
            was_filled = not math.isnan(after)
            assert was_filled == (interior and gap <= MAX_HOURS)


@given(st.lists(series, min_size=1, max_size=3))
def test_pipeline_keeps_rows_and_order(make_hourly, per_city) -> None:
    cities = ["Kathmandu", "Pokhara", "Dharan"]
    df = pd.concat(
        [make_hourly(v, city=c) for v, c in zip(per_city, cities)], ignore_index=True
    )
    out = default_pipeline().run(df)
    assert out.index.equals(df.index)
    assert out[["time", "city"]].equals(df[["time", "city"]])
    assert out["pm2_5"].notna().sum() >= df["pm2_5"].notna().sum()
