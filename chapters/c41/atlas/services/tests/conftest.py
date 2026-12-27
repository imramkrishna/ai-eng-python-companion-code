import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from atlas_ai.app import create_app
from atlas_ai.settings import get_settings

TOKEN = "test-token-123"
RECORDINGS = Path(__file__).parent / "recordings"


@pytest.fixture
def app_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("ATLAS_AI_SERVICE_TOKEN", TOKEN)
    monkeypatch.setenv(
        "ATLAS_AI_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost/c41"
    )
    get_settings.cache_clear()
    app = create_app()
    with TestClient(app, headers={"X-Service-Token": TOKEN}) as client:
        yield client
    app.dependency_overrides.clear()
    get_settings.cache_clear()


@pytest.fixture
def fake_model():
    """Factory: a chat model that replies with the given texts, in order."""

    def _make(*replies: str) -> GenericFakeChatModel:
        return GenericFakeChatModel(messages=iter([AIMessage(r) for r in replies]))

    return _make


@pytest.fixture
def recorded_model():
    """Replay a response recorded from the real provider (see record_llm.py)."""

    def _load(name: str) -> GenericFakeChatModel:
        data = json.loads((RECORDINGS / f"{name}.json").read_text(encoding="utf-8"))
        message = AIMessage(**data["message"])
        return GenericFakeChatModel(messages=iter([message]))

    return _load
