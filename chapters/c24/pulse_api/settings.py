from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PULSE_API_", env_file=".env")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/c24"
    jwt_secret: SecretStr = SecretStr("change-me-in-production-32-bytes!")
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
