from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration for the Atlas AI service, read from ATLAS_AI_* variables."""

    model_config = SettingsConfigDict(env_prefix="ATLAS_AI_", env_file=".env")

    service_token: SecretStr
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/atlas"
    # psycopg (not SQLAlchemy) URL for LangGraph's checkpoint tables
    checkpoint_url: str = "postgresql://postgres:postgres@localhost:5432/atlas"
    chat_model: str = "openai:gpt-5.4-mini"
    embedding_model: str = "text-embedding-3-small"
    environment: str = "dev"


@lru_cache
def get_settings() -> Settings:
    return Settings()
