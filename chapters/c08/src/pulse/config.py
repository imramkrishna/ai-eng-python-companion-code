"""Minimal stand-in for Chapter 5's settings module (not shown in Chapter 8)."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    data_dir: Path = Path("data")
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/pulse"
    cities: list[str] = ["Kathmandu", "Pokhara", "Biratnagar", "Bharatpur", "Dharan"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
