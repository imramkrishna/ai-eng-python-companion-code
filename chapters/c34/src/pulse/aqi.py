PM25_BREAKPOINTS = [
    (9.0, "Good"),
    (35.4, "Moderate"),
    (55.4, "Unhealthy for Sensitive Groups"),
    (125.4, "Unhealthy"),
    (225.4, "Very Unhealthy"),
]


def pm25_category(value: float) -> str:
    for upper, label in PM25_BREAKPOINTS:
        if value <= upper:
            return label
    return "Hazardous"
