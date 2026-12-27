import math

import pytest

from pulse.aqi import pm25_category

BOUNDARIES = [
    (0.0, "Good"),
    (9.0, "Good"),
    (9.07, "Good"),  # the EPA truncates to one decimal: 9.07 -> 9.0
    (9.1, "Moderate"),
    (35.5, "Unhealthy for Sensitive Groups"),
    (225.5, "Hazardous"),
]


@pytest.mark.parametrize(("value", "expected"), BOUNDARIES, ids=lambda p: str(p))
def test_category_at_boundaries(value: float, expected: str) -> None:
    assert pm25_category(value) == expected


@pytest.mark.parametrize("bad", [-0.1, math.nan], ids=["negative", "nan"])
def test_rejects_impossible_values(bad: float) -> None:
    with pytest.raises(ValueError, match="non-negative"):
        pm25_category(bad)
