def describe_wind(kmh: float) -> str:
    """Return a rough description of a wind speed in km/h."""
    if kmh < 1:
        return "calm"
    elif kmh <= 19:
        return "light"
    elif kmh <= 38:
        return "moderate"
    return "strong"


speeds = [0.4, 12.5, 27.0, 61.2]
for kmh in speeds:
    label = describe_wind(kmh)
    note = " (check sensor)" if kmh > 60 else ""
    print(f"{kmh:>5} km/h is {label}{note}")
