# Stand-in for the Atlas settings module (only the fields llm.py uses).
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ATLAS_")
    chat_model: str = "openai:gpt-5.4-mini"
    fallback_chat_model: str | None = "anthropic:claude-sonnet-5-5"
    embedding_model: str = "openai:text-embedding-3-small"


@lru_cache
def get_settings() -> Settings:
    return Settings()
