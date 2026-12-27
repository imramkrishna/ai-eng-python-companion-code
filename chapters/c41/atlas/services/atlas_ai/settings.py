from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration for the Atlas AI service, read from ATLAS_AI_* variables."""

    model_config = SettingsConfigDict(env_prefix="ATLAS_AI_", env_file=".env")

    service_token: SecretStr  # required: the service refuses to start without it
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/atlas"
    # Model ids change often: configure them, never hard-code them in call sites.
    chat_model: str = "openai:gpt-5.4-mini"
    embedding_model: str = "text-embedding-3-small"
    environment: str = "dev"


@lru_cache
def get_settings() -> Settings:
    return Settings()
