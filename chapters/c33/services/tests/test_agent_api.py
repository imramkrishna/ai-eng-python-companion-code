import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from atlas_ai.app import create_app
from atlas_ai.graph.atlas_graph import AtlasContext
from atlas_ai.graph.routes import get_context_factory
from atlas_ai.settings import get_settings
from tests.fakes import FakeRetriever, FlakyAnalyst, scripted_model

TOKEN = "test-token"
HEADERS = {"X-Service-Token": TOKEN}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("ATLAS_AI_SERVICE_TOKEN", TOKEN)
    monkeypatch.setenv(
        "ATLAS_AI_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost/c33"
    )
    monkeypatch.setenv(
        "ATLAS_AI_CHECKPOINT_URL", "postgresql://postgres:postgres@localhost/c33"
    )
    get_settings.cache_clear()
    app = create_app()

    def fake_context(owner_id: int) -> AtlasContext:
        model = scripted_model("docs", "1", "Page the Field Operations Lead [1].")
        return AtlasContext(owner_id, model, FakeRetriever(), FlakyAnalyst())

    app.dependency_overrides[get_context_factory] = lambda: fake_context
    with TestClient(app) as test_client:
        yield test_client
    get_settings.cache_clear()


def parse_sse(body: str) -> list[tuple[str, dict]]:
    events = []
    for block in body.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((fields["event"], json.loads(fields["data"])))
    return events


def test_agent_streams_tokens_then_a_cited_answer(client: TestClient) -> None:
    body = {
        "question": "Who do we page when a station dies?",
        "owner_id": 7,
        "thread_id": "conv-42",
    }
    response = client.post("/v1/agent", json=body, headers=HEADERS)
    events = parse_sse(response.text)
    kinds = [kind for kind, _ in events]
    assert kinds[0] == "stage" and kinds[-1] == "answer"
    tokens = "".join(d["text"] for k, d in events if k == "token")
    assert tokens == "Page the Field Operations Lead [1]."
    answer = events[-1][1]
    assert answer["route"] == "docs"
    assert answer["citations"][0]["chunk_index"] == 2


def test_agent_requires_service_token(client: TestClient) -> None:
    body = {"question": "Hello there", "owner_id": 7, "thread_id": "conv-1"}
    assert client.post("/v1/agent", json=body).status_code == 401
