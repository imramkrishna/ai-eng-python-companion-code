"""Core domain objects for Pulse: cities, seasons and validated readings."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


@dataclass(frozen=True, slots=True)
class City:
    """A city Pulse monitors. Immutable, hashable and cheap to store."""

    name: str
    province: str
    latitude: float
    longitude: float
    elevation_m: float

    def __post_init__(self) -> None:
        if not -90 <= self.latitude <= 90:
            raise ValueError(f"{self.name}: latitude {self.latitude} out of range")
        if not -180 <= self.longitude <= 180:
            raise ValueError(f"{self.name}: longitude {self.longitude} out of range")

    @property
    def slug(self) -> str:
        """Lower-case key used in file names, e.g. 'kathmandu'."""
        return self.name.lower()


CITIES: dict[str, City] = {
    city.slug: city
    for city in (
        City("Kathmandu", "Bagmati", 27.7172, 85.3240, 1400),
        City("Pokhara", "Gandaki", 28.2096, 83.9856, 822),
        City("Biratnagar", "Koshi", 26.4525, 87.2718, 72),
        City("Bharatpur", "Bagmati", 27.6833, 84.4333, 208),
        City("Dharan", "Koshi", 26.8125, 87.2836, 349),
    )
}


def get_city(name: str) -> City:
    """Look up a city by name, ignoring case and surrounding spaces."""
    try:
        return CITIES[name.strip().lower()]
    except KeyError:
        raise ValueError(f"unknown city {name!r}; see pulse.models.CITIES") from None


class Season(StrEnum):
    """Nepal's climate seasons as Pulse uses them."""

    WINTER = "winter"  # Dec-Feb
    PRE_MONSOON = "pre-monsoon"  # Mar-May
    MONSOON = "monsoon"  # Jun-Sep
    POST_MONSOON = "post-monsoon"  # Oct-Nov

    @classmethod
    def from_month(cls, month: int) -> "Season":
        if month in (12, 1, 2):
            return cls.WINTER
        if 3 <= month <= 5:
            return cls.PRE_MONSOON
        if 6 <= month <= 9:
            return cls.MONSOON
        if month in (10, 11):
            return cls.POST_MONSOON
        raise ValueError(f"month must be 1-12, got {month}")


NUMERIC_FIELDS = (
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "pm2_5",
    "pm10",
)


class Reading(BaseModel):
    """One validated hourly observation for one city (the tidy Pulse schema)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    time: datetime
    city: str
    temperature_2m: float | None = Field(default=None, ge=-60, le=60)
    relative_humidity_2m: float | None = Field(default=None, ge=0, le=100)
    precipitation: float | None = Field(default=None, ge=0)
    wind_speed_10m: float | None = Field(default=None, ge=0)
    pm2_5: float | None = Field(default=None, ge=0, le=1000)
    pm10: float | None = Field(default=None, ge=0, le=2000)

    @field_validator("city", mode="before")
    @classmethod
    def canonical_city(cls, value: object) -> object:
        # "KATHMANDU " -> "Kathmandu"; unknown names fail validation
        return get_city(value).name if isinstance(value, str) else value

    @field_validator(*NUMERIC_FIELDS, mode="before")
    @classmethod
    def blank_is_missing(cls, value: object) -> object:
        # CSV files encode a missing value as an empty string
        return None if isinstance(value, str) and not value.strip() else value

    @model_validator(mode="after")
    def pm25_within_pm10(self) -> Self:
        # PM2.5 particles are a subset of PM10, so PM2.5 > PM10 means a bad sensor
        if self.pm2_5 is not None and self.pm10 is not None and self.pm2_5 > self.pm10:
            raise ValueError(f"pm2_5 ({self.pm2_5}) exceeds pm10 ({self.pm10})")
        return self
