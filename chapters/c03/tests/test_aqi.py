import math
from itertools import pairwise

import pytest

from pulse.aqi import PM25_BREAKPOINTS, pm25_category


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (9.0, "Good"),
        (9.07, "Good"),  # truncated to 9.0
        (9.1, "Moderate"),
        (35.5, "Unhealthy for Sensitive Groups"),
        (225.5, "Hazardous"),
        (812.0, "Hazardous"),
    ],
)
def test_category_boundaries(value: float, expected: str) -> None:
    assert pm25_category(value) == expected


@pytest.mark.parametrize("bad", [-0.1, math.nan])
def test_rejects_impossible_values(bad: float) -> None:
    with pytest.raises(ValueError, match="non-negative"):
        pm25_category(bad)


def test_breakpoints_leave_no_gaps() -> None:
    for lower, upper in pairwise(PM25_BREAKPOINTS):
        assert upper.low == pytest.approx(lower.high + 0.1)
