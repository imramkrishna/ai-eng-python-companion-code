"""Stand-in for Chapter 3's module (same public API)."""

PM25_BREAKPOINTS: tuple[tuple[float, str], ...] = (
    (9.0, "Good"),
    (35.4, "Moderate"),
    (55.4, "Unhealthy for Sensitive Groups"),
    (125.4, "Unhealthy"),
    (225.4, "Very Unhealthy"),
)


def pm25_category(value: float) -> str:
    if value < 0:
        raise ValueError(f"PM2.5 cannot be negative: {value}")
    for upper, label in PM25_BREAKPOINTS:
        if value <= upper:
            return label
    return "Hazardous"
