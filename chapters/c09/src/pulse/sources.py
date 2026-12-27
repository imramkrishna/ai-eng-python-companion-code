"""Data sources. DataSource is Chapter 4's ABC; OpenMeteoAPISource is new in Ch 9."""

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from datetime import date

import httpx
import pandas as pd

from pulse.errors import SourceError


class DataSource(ABC):
    @abstractmethod
    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame: ...


FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_VARS = (
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
)
AIR_VARS = ("pm2_5", "pm10")
TIDY_COLUMNS = ["time", "city", *WEATHER_VARS, *AIR_VARS]
COORDINATES = {  # city -> (latitude, longitude), from data/raw/stations.xlsx
    "Kathmandu": (27.7172, 85.3240),
    "Pokhara": (28.2096, 83.9856),
    "Biratnagar": (26.4525, 87.2718),
    "Bharatpur": (27.6833, 84.4333),
    "Dharan": (26.8125, 87.2836),
}


def hourly_frame(payload: dict, variables: Sequence[str]) -> pd.DataFrame:
    """Turn an Open-Meteo `hourly` block into a DataFrame with a `time` column."""
    hourly = payload.get("hourly", {})
    missing = [v for v in ("time", *variables) if v not in hourly]
    if missing:
        raise SourceError(f"response is missing hourly fields {missing}")
    df = pd.DataFrame({v: hourly[v] for v in ("time", *variables)})
    df["time"] = pd.to_datetime(df["time"])  # local time: we asked for Asia/Kathmandu
    return df.astype({v: "float64" for v in variables})


class OpenMeteoAPISource(DataSource):
    """Hourly weather + air quality for one city from the Open-Meteo HTTP APIs."""

    def __init__(
        self,
        client: httpx.Client,
        *,
        weather_url: str = FORECAST_URL,
        coordinates: Mapping[str, tuple[float, float]] = COORDINATES,
    ) -> None:
        self._client = client
        self._weather_url = weather_url
        self._coordinates = coordinates

    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame:
        if start > end:
            raise ValueError(f"start {start} is after end {end}")
        try:
            lat, lon = self._coordinates[city]
        except KeyError:
            raise SourceError(f"no coordinates for city {city!r}") from None
        weather = self._hourly(self._weather_url, lat, lon, WEATHER_VARS, start, end)
        air = self._hourly(AIR_URL, lat, lon, AIR_VARS, start, end)
        df = weather.merge(air, on="time", how="outer", validate="one_to_one")
        return df.assign(city=city)[TIDY_COLUMNS]

    def _hourly(
        self,
        url: str,
        lat: float,
        lon: float,
        variables: Sequence[str],
        start: date,
        end: date,
    ) -> pd.DataFrame:
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": ",".join(variables),
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "timezone": "Asia/Kathmandu",
        }
        try:
            response = self._client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            reason = _reason(exc.response)
            raise SourceError(f"{url} returned {status}: {reason}") from exc
        except httpx.RequestError as exc:  # DNS, refused, timeouts, resets
            host = exc.request.url.host
            raise SourceError(f"request to {host} failed: {exc!r}") from exc
        except ValueError as exc:  # body was not JSON
            raise SourceError(f"{url} returned a non-JSON body") from exc
        return hourly_frame(payload, variables)


def _reason(response: httpx.Response) -> str:
    """Open-Meteo explains 4xx errors as {"error": true, "reason": "..."}."""
    try:
        return str(response.json().get("reason", response.reason_phrase))
    except ValueError:
        return response.reason_phrase
