import math

PM25_BREAKPOINTS = [
    (9.0, "Good"),
    (35.4, "Moderate"),
    (55.4, "Unhealthy for Sensitive Groups"),
    (125.4, "Unhealthy"),
    (225.4, "Very Unhealthy"),
    (math.inf, "Hazardous"),
]


def pm25_category(value: float) -> str:
    if value is None or math.isnan(value):
        return "Unknown"
    v = round(value, 1)
    for upper, name in PM25_BREAKPOINTS:
        if v <= upper:
            return name
    return "Hazardous"
