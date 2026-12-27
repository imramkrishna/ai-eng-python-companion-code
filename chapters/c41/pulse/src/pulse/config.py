"""Application settings from environment variables (PULSE_*) and .env."""

from functools import cache
from pathlib import Path
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

DEFAULT_CITIES = ["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PULSE_", env_file=".env", extra="ignore"
    )

    data_dir: Path = Path("data")
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/pulse"
    cities: Annotated[list[str], NoDecode] = DEFAULT_CITIES

    @field_validator("cities", mode="before")
    @classmethod
    def split_cities(cls, value: object) -> object:
        """Accept PULSE_CITIES=kathmandu,pokhara as well as a real list."""
        if isinstance(value, str):
            value = [part.strip().lower() for part in value.split(",")]
            value = [city for city in value if city]
        if not value:
            raise ValueError("need at least one city")
        return value


@cache
def get_settings() -> Settings:
    """Build Settings once per process; tests call get_settings.cache_clear()."""
    return Settings()
