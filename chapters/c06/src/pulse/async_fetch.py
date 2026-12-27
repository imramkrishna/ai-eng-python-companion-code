"""Concurrent Open-Meteo downloads with httpx.AsyncClient."""

import asyncio
import logging
from datetime import date
from typing import Any

import httpx
import pandas as pd

from pulse.models import City

log = logging.getLogger(__name__)

WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_VARS = "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
AIR_VARS = "pm2_5,pm10"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def make_client(**kwargs: Any) -> httpx.AsyncClient:
    """One shared client = one connection pool for the whole batch."""
    return httpx.AsyncClient(
        timeout=httpx.Timeout(10.0, connect=5.0),
        limits=httpx.Limits(max_connections=10),
        **kwargs,
    )


async def get_json(
    client: httpx.AsyncClient,
    url: str,
    params: dict[str, str],
    *,
    attempts: int = 3,
    base_delay: float = 0.5,
) -> dict[str, Any]:
    for attempt in range(1, attempts + 1):
        try:
            response = await client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status not in RETRYABLE_STATUS or attempt == attempts:
                raise  # a 400 or 404 will not fix itself
            reason = str(status)
        except httpx.TransportError as exc:  # timeouts, connection resets, DNS
            if attempt == attempts:
                raise
            reason = type(exc).__name__
        delay = base_delay * 2 ** (attempt - 1)
        host = httpx.URL(url).host
        log.warning("%s attempt %d: %s, retry in %.1fs", host, attempt, reason, delay)
        await asyncio.sleep(delay)
    raise RuntimeError("unreachable")


async def fetch_city(
    client: httpx.AsyncClient, city: City, start: date, end: date
) -> pd.DataFrame:
    """Weather and air quality for one city, requested concurrently."""
    common = {
        "latitude": str(city.latitude),
        "longitude": str(city.longitude),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "timezone": "Asia/Kathmandu",
    }
    async with asyncio.TaskGroup() as tg:
        weather = tg.create_task(
            get_json(client, WEATHER_URL, {**common, "hourly": WEATHER_VARS})
        )
        air = tg.create_task(get_json(client, AIR_URL, {**common, "hourly": AIR_VARS}))
    frame = pd.DataFrame(weather.result()["hourly"]).merge(
        pd.DataFrame(air.result()["hourly"]), on="time", how="outer"
    )
    frame["time"] = pd.to_datetime(frame["time"])
    frame.insert(1, "city", city.name)
    return frame


async def fetch_all(
    cities: list[City],
    start: date,
    end: date,
    *,
    client: httpx.AsyncClient | None = None,
    max_concurrency: int = 4,
) -> pd.DataFrame:
    """All cities in the tidy Pulse schema; at most `max_concurrency` at once."""
    if client is None:
        async with make_client() as own_client:
            return await fetch_all(
                cities, start, end, client=own_client, max_concurrency=max_concurrency
            )
    semaphore = asyncio.Semaphore(max_concurrency)

    async def one(city: City) -> pd.DataFrame:
        async with semaphore:
            return await fetch_city(client, city, start, end)

    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(one(city)) for city in cities]
    return pd.concat([task.result() for task in tasks], ignore_index=True)


def fetch_all_sync(
    cities: list[City], start: date, end: date, **kwargs: Any
) -> pd.DataFrame:
    """Bridge for synchronous callers: scripts, cron jobs, Django views."""
    return asyncio.run(fetch_all(cities, start, end, **kwargs))
