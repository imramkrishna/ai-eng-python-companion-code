"""Stand-in for Chapter 5's pulse.config (canonical names only)."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PULSE_")
    data_dir: Path = Path("data")
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/pulse"
    cities: list[str] = ["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
