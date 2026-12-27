"""Stub of Chapter 3's module (canon API) so Chapter 15 code runs."""

import math

PM25_BREAKPOINTS: list[tuple[float, float, str]] = [
    (0.0, 9.0, "Good"),
    (9.1, 35.4, "Moderate"),
    (35.5, 55.4, "Unhealthy for Sensitive Groups"),
    (55.5, 125.4, "Unhealthy"),
    (125.5, 225.4, "Very Unhealthy"),
    (225.5, math.inf, "Hazardous"),
]


def pm25_category(value: float) -> str:
    if value is None or math.isnan(value) or value < 0:
        raise ValueError(f"invalid PM2.5 value: {value!r}")
    v = math.floor(value * 10) / 10  # EPA truncates to one decimal
    for low, high, name in PM25_BREAKPOINTS:
        if v <= high:
            return name
    return "Hazardous"
