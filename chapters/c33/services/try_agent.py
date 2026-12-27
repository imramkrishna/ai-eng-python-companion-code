"""Call POST /v1/agent in-process with fakes and print the raw SSE stream."""

import os

from fastapi.testclient import TestClient

os.environ["ATLAS_AI_SERVICE_TOKEN"] = "dev-secret"
os.environ["ATLAS_AI_DATABASE_URL"] = (
    "postgresql+psycopg://postgres:postgres@localhost/c33"
)
os.environ["ATLAS_AI_CHECKPOINT_URL"] = "postgresql://postgres:postgres@localhost/c33"

from atlas_ai.app import create_app
from atlas_ai.graph.atlas_graph import AtlasContext
from atlas_ai.graph.routes import get_context_factory
from tests.fakes import FakeRetriever, FlakyAnalyst, scripted_model


def fake_context(owner_id: int) -> AtlasContext:
    model = scripted_model(
        "docs", "1", "Backfill it [4].", "Page the Field Operations Lead [1]."
    )
    return AtlasContext(owner_id, model, FakeRetriever(), FlakyAnalyst())


app = create_app()
app.dependency_overrides[get_context_factory] = lambda: fake_context
with TestClient(app) as client:
    response = client.post(
        "/v1/agent",
        headers={"X-Service-Token": "dev-secret"},
        json={
            "question": "Who do we page when a station dies?",
            "owner_id": 7,
            "thread_id": "conv-43",
        },
    )
    print(response.status_code, response.headers["content-type"])
    print(response.text)
