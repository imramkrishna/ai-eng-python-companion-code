"""Stub of Chapter 3's aqi module."""
import math

PM25_BREAKPOINTS = [
    (0.0, 9.0, "Good"),
    (9.1, 35.4, "Moderate"),
    (35.5, 55.4, "Unhealthy for Sensitive Groups"),
    (55.5, 125.4, "Unhealthy"),
    (125.5, 225.4, "Very Unhealthy"),
    (225.5, math.inf, "Hazardous"),
]


def pm25_category(value: float) -> str:
    v = round(value, 1)
    for low, high, name in PM25_BREAKPOINTS:
        if v <= high:
            return name
    return "Hazardous"
