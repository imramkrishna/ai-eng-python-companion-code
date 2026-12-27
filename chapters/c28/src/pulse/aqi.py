"""Stand-in for Chapter 3's module (same public API)."""

PM25_BREAKPOINTS = [
    (0.0, 9.0, "Good"),
    (9.1, 35.4, "Moderate"),
    (35.5, 55.4, "Unhealthy for Sensitive Groups"),
    (55.5, 125.4, "Unhealthy"),
    (125.5, 225.4, "Very Unhealthy"),
    (225.5, float("inf"), "Hazardous"),
]


def pm25_category(value: float) -> str:
    for low, high, label in PM25_BREAKPOINTS:
        if value <= high:
            return label
    return "Hazardous"
