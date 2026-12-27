"""Settings for the Atlas AI service, read from ATLAS_AI_* environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ATLAS_AI_", env_file=".env")

    service_token: str  # shared secret with Django; no default on purpose
    chat_model: str = "openai:gpt-5.4-mini"  # "fake" runs fully offline
    database_url: str = "postgresql://postgres:postgres@localhost:5432/atlas"
    warehouse_url: str = "postgresql://pulse_reader@localhost:5432/pulse"


@lru_cache
def get_ai_settings() -> AISettings:
    return AISettings()
