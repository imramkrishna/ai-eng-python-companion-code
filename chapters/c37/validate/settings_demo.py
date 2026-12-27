"""Secrets come from the environment, typed and hidden from logs."""

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class SecuritySettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ATLAS_", env_file=".env")

    secret_key: SecretStr = Field(min_length=50)
    jwt_signing_key: SecretStr = Field(min_length=32)
    allowed_origins: list[str] = ["https://atlas.pulselabs.example"]


settings = SecuritySettings()
print("secret_key:", repr(settings.secret_key))
print("as text:   ", f"{settings.jwt_signing_key}")
print("key length:", len(settings.secret_key.get_secret_value()))
