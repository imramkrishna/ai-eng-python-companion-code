import pytest

from pulse.aqi import pm25_category


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0.0, "Good"),
        (9.0, "Good"),
        (9.1, "Moderate"),
        (35.4, "Moderate"),
        (35.5, "Unhealthy for Sensitive Groups"),
        (55.4, "Unhealthy for Sensitive Groups"),
        (55.5, "Unhealthy"),
        (125.4, "Unhealthy"),
        (125.5, "Very Unhealthy"),
        (225.4, "Very Unhealthy"),
        (225.5, "Hazardous"),
        (812.0, "Hazardous"),
    ],
)
def test_category_boundaries(value: float, expected: str) -> None:
    assert pm25_category(value) == expected


def test_typical_kathmandu_winter_value() -> None:
    assert pm25_category(48.2) == "Unhealthy for Sensitive Groups"
