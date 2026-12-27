import pytest

from pulse.units import (
    RawReading,
    parse_measurement,
    to_kmh,
    validate_reading,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("10.4 km/h", (10.4, "km/h")),
        ("  3.1   m/s ", (3.1, "m/s")),
        ("16.6", (16.6, "")),
        ("0.0", (0.0, "")),  # zero is a real reading, not a missing one
        ("ERR", None),
        ("", None),
        (None, None),
        ("-999", None),
    ],
)
def test_parse_measurement(
    text: str | None, expected: tuple[float, str] | None
) -> None:
    assert parse_measurement(text) == expected


@pytest.mark.parametrize("text", ["fast", "10 km / h", "1,2 km/h"])
def test_parse_measurement_rejects_garbage(text: str) -> None:
    with pytest.raises(ValueError):
        parse_measurement(text)


def test_unknown_unit_names_the_known_ones() -> None:
    with pytest.raises(ValueError, match="known: km/h, m/s, mph, kn"):
        to_kmh(3.0, "furlongs/fortnight")


def test_validate_reading_is_independent_between_calls() -> None:
    bad: RawReading = {
        "city": "Dharan",
        "temperature_2m": None,
        "pm2_5": 74.6,
        "wind_speed_10m": 10.4,
    }
    good: RawReading = {
        "city": "Pokhara",
        "temperature_2m": 0.0,
        "pm2_5": 21.0,
        "wind_speed_10m": 3.0,
    }
    assert validate_reading(bad) == ["Dharan: temperature_2m is missing"]
    assert validate_reading(good) == []  # the mutable-default bug would fail here
