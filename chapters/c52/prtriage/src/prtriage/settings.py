from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class TriageSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TRIAGE_", env_file=".env")

    # Used only by the MCP server process; the agent never sees it.
    github_token: SecretStr = SecretStr("ghp_test")
    github_api_url: str = "https://api.github.com"
    github_api_version: str = "2026-03-10"
    fake_github: bool = False  # serve the in-memory fake instead of api.github.com
    allowed_repos: list[str] = ["pulselabs/pulse"]

    # MCP server address and the two client tokens (read-only and read+write).
    mcp_url: str = "http://127.0.0.1:8052/mcp"
    mcp_read_token: SecretStr = SecretStr("dev-read-token")
    mcp_write_token: SecretStr = SecretStr("dev-write-token")

    database_url: str = "postgresql://postgres:postgres@localhost:5432/c52"
    webhook_secret: SecretStr = SecretStr("dev-webhook-secret")
    approver_token: SecretStr = SecretStr("dev-approver-token")
    model: str = "openai:gpt-5.4-mini"  # model ids change; keep them in config


@lru_cache
def get_settings() -> TriageSettings:
    return TriageSettings()
