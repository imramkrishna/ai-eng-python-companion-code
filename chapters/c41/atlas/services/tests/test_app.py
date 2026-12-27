from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from atlas_ai.app import create_app
from atlas_ai.settings import Settings, get_settings

TOKEN = "test-token-123"


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("ATLAS_AI_SERVICE_TOKEN", TOKEN)
    monkeypatch.setenv(
        "ATLAS_AI_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost/c41"
    )
    get_settings.cache_clear()  # re-read the environment for every test
    with TestClient(create_app()) as test_client:
        yield test_client
    get_settings.cache_clear()


def test_health_needs_no_token(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0", "database": "ok"}


@pytest.mark.parametrize("headers", [{}, {"X-Service-Token": "wrong"}])
def test_v1_rejects_bad_tokens(client: TestClient, headers: dict[str, str]) -> None:
    response = client.get("/v1/info", headers=headers)
    assert response.status_code == 401


def test_v1_accepts_service_token(client: TestClient) -> None:
    response = client.get("/v1/info", headers={"X-Service-Token": TOKEN})
    assert response.status_code == 200
    assert response.json()["chat_model"] == "openai:gpt-5.4-mini"


def test_settings_can_be_overridden(client: TestClient) -> None:
    custom = Settings(service_token=TOKEN, chat_model="anthropic:claude-sonnet-5-5")
    client.app.dependency_overrides[get_settings] = lambda: custom
    response = client.get("/v1/info", headers={"X-Service-Token": TOKEN})
    assert response.json()["chat_model"] == "anthropic:claude-sonnet-5-5"
