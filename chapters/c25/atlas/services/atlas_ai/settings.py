from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ATLAS_AI_", env_file=".env", extra="ignore"
    )

    service_token: str = "dev-service-token"
    chat_model: str = "openai:gpt-5.4-mini"
    fail_first: int = 0  # demo only: answer 503 to the first N ingest calls


@lru_cache
def get_settings() -> Settings:
    return Settings()
