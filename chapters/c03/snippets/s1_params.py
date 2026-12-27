def air_quality_params(
    lat: float,
    lon: float,
    /,
    start: str,
    end: str | None = None,
    *,
    fields: tuple[str, ...] = ("pm2_5", "pm10"),
    timezone: str = "Asia/Kathmandu",
    **extra: str,
) -> dict[str, object]:
    """Build query parameters for the Open-Meteo air-quality API."""
    params: dict[str, object] = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start,
        "end_date": end or start,
        "hourly": ",".join(fields),
        "timezone": timezone,
    }
    params.update(extra)
    return params
