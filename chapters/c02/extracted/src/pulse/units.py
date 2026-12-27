"""Unit conversion and validation for raw Pulse sensor readings.

Legacy station exports store measurements as text such as ``"10.4 km/h"``,
write ``-999`` for a missing temperature and ``"ERR"`` when a sensor fails.
This module turns that text into floats in Pulse's canonical units (°C, km/h,
µg/m³) and reports implausible values instead of silently dropping them.
"""

from typing import TypedDict

MISSING_SENTINEL = -999.0

KMH_PER_UNIT: dict[str, float] = {
    "km/h": 1.0,
    "m/s": 3.6,
    "mph": 1.609344,
    "kn": 1.852,
}

# Plausible ranges in canonical units (inclusive), wide enough for all of Nepal.
VALID_RANGES: dict[str, tuple[float, float]] = {
    "temperature_2m": (-40.0, 50.0),
    "pm2_5": (0.0, 1_000.0),
    "wind_speed_10m": (0.0, 200.0),
}


class RawReading(TypedDict):
    """One legacy reading after parsing, in canonical units."""

    city: str
    temperature_2m: float | None
    pm2_5: float | None
    wind_speed_10m: float | None


def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert degrees Celsius to degrees Fahrenheit.

    >>> celsius_to_fahrenheit(0.0)
    32.0
    >>> celsius_to_fahrenheit(-40.0)
    -40.0
    """
    return celsius * 9 / 5 + 32


def to_kmh(value: float, unit: str) -> float:
    """Convert a wind speed to km/h.

    Args:
        value: The speed, expressed in ``unit``.
        unit: A key of ``KMH_PER_UNIT`` such as ``"m/s"``.

    Returns:
        The speed in km/h.

    Raises:
        ValueError: If ``unit`` is not a known speed unit.

    >>> to_kmh(10.0, "m/s")
    36.0
    """
    factor = KMH_PER_UNIT.get(unit)
    if factor is None:
        known = ", ".join(KMH_PER_UNIT)
        raise ValueError(f"unknown speed unit {unit!r} (known: {known})")
    return value * factor


def parse_measurement(text: str | None) -> tuple[float, str] | None:
    """Split a cell such as ``"10.4 km/h"`` into a value and a unit.

    Returns ``None`` for the missing-value markers used by legacy exports:
    ``None``, a blank cell, ``"ERR"``, ``"NA"``, ``"N/A"`` and ``-999``.
    A bare number gets the empty unit ``""``.

    Raises:
        ValueError: If the text is neither a marker nor ``number [unit]``.

    >>> parse_measurement(" 10.4 km/h ")
    (10.4, 'km/h')
    >>> parse_measurement("16.6")
    (16.6, '')
    >>> parse_measurement("ERR") is None, parse_measurement("-999.0") is None
    (True, True)
    """
    match (text or "").split():
        case [] | ["ERR" | "NA" | "N/A"]:
            return None
        case [number]:
            value, unit = float(number), ""
        case [number, unit]:
            value = float(number)
        case _:
            raise ValueError(f"cannot parse measurement {text!r}")
    if value == MISSING_SENTINEL:  # exact comparison is safe: -999.0 is exact
        return None
    return value, unit


def parse_value(text: str | None) -> float | None:
    """Return only the number of a measurement cell, or ``None`` if missing."""
    parsed = parse_measurement(text)
    return None if parsed is None else parsed[0]


def parse_wind_kmh(text: str | None) -> float | None:
    """Parse a wind cell such as ``"5 m/s"`` into km/h; bare numbers are km/h.

    >>> parse_wind_kmh("5 m/s"), parse_wind_kmh("12"), parse_wind_kmh("ERR")
    (18.0, 12.0, None)
    """
    parsed = parse_measurement(text)
    if parsed is None:
        return None
    value, unit = parsed
    return to_kmh(value, unit or "km/h")


def normalize_city(name: str) -> str:
    """Normalize spacing and capitalization of a city name.

    >>> normalize_city("  KATHMANDU ")
    'Kathmandu'
    """
    return " ".join(name.split()).title()


def validate_reading(reading: RawReading) -> list[str]:
    """Describe every missing or implausible value in a reading.

    Returns:
        One message per problem; an empty list means the reading is usable.

    >>> validate_reading(
    ...     {"city": "Dharan", "temperature_2m": 0.0, "pm2_5": None,
    ...      "wind_speed_10m": 250.0}
    ... )
    ['Dharan: pm2_5 is missing', 'Dharan: wind_speed_10m=250 outside [0, 200]']
    """
    checks = [
        ("temperature_2m", reading["temperature_2m"]),
        ("pm2_5", reading["pm2_5"]),
        ("wind_speed_10m", reading["wind_speed_10m"]),
    ]
    problems = []  # a fresh list on every call
    for field, value in checks:
        low, high = VALID_RANGES[field]
        if value is None:
            problems.append(f"{reading['city']}: {field} is missing")
        elif not low <= value <= high:
            problems.append(
                f"{reading['city']}: {field}={value:g} outside [{low:g}, {high:g}]"
            )
    return problems
