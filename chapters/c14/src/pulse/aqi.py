"""US EPA 2024 PM2.5 (24-hour) categories (Chapter 3)."""

import math

PM25_BREAKPOINTS: list[tuple[float, str]] = [
    (9.0, "Good"),
    (35.4, "Moderate"),
    (55.4, "Unhealthy for Sensitive Groups"),
    (125.4, "Unhealthy"),
    (225.4, "Very Unhealthy"),
    (math.inf, "Hazardous"),
]


def pm25_category(value: float) -> str:
    if value < 0 or math.isnan(value):
        raise ValueError(f"invalid PM2.5 value: {value}")
    v = round(value, 1)
    for upper, label in PM25_BREAKPOINTS:
        if v <= upper:
            return label
    raise AssertionError("unreachable")
