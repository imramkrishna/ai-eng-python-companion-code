"""Configuration for the Atlas AI service, read from ATLAS_* environment variables."""

from functools import cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ATLAS_", env_file=".env", extra="ignore"
    )

    chat_model: str = "openai:gpt-5.4-mini"  # "provider:model"
    embedding_model: str = "openai:text-embedding-3-small"
    llm_base_url: str | None = None  # e.g. http://localhost:11434/v1 for Ollama
    llm_api_key: SecretStr | None = None  # None: the SDK reads its own env var
    llm_timeout_s: float = 60.0
    llm_max_retries: int = 3
    max_output_tokens: int = 1024


@cache
def get_ai_settings() -> AISettings:
    return AISettings()
