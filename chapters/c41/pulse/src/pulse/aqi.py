"""US EPA PM2.5 categories (2024 revision) for the Pulse dashboard."""

import math
from typing import NamedTuple


class Breakpoint(NamedTuple):
    low: float  # µg/m³, inclusive
    high: float  # µg/m³, inclusive
    category: str


# 24-hour PM2.5 breakpoints from the EPA's 2024 AQI revision.
PM25_BREAKPOINTS: tuple[Breakpoint, ...] = (
    Breakpoint(0.0, 9.0, "Good"),
    Breakpoint(9.1, 35.4, "Moderate"),
    Breakpoint(35.5, 55.4, "Unhealthy for Sensitive Groups"),
    Breakpoint(55.5, 125.4, "Unhealthy"),
    Breakpoint(125.5, 225.4, "Very Unhealthy"),
    Breakpoint(225.5, math.inf, "Hazardous"),
)

CATEGORIES: tuple[str, ...] = tuple(bp.category for bp in PM25_BREAKPOINTS)


def pm25_category(value: float) -> str:
    """Return the EPA category for a PM2.5 concentration in µg/m³.

    The EPA truncates PM2.5 to one decimal place before the lookup,
    so 9.07 counts as 9.0 ("Good"), not 9.1 ("Moderate").
    """
    if math.isnan(value) or value < 0:
        raise ValueError(f"PM2.5 must be a non-negative number, got {value!r}")
    if value >= PM25_BREAKPOINTS[-1].low:  # also covers inf and 1e308
        return PM25_BREAKPOINTS[-1].category  # value * 10 could overflow below
    truncated = math.floor(value * 10) / 10
    return next(bp.category for bp in PM25_BREAKPOINTS if truncated <= bp.high)
