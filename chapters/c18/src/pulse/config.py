from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PULSE_", env_file=".env")
    data_dir: Path = Path("data")
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/c18"
    cities: list[str] = ["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]
    slack_webhook_url: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
