from fastapi.testclient import TestClient

from atlas_ai.app import get_retriever
from atlas_ai.llm import get_chat_model
from atlas_ai.rag.answer import RetrievedChunk

HANDBOOK = RetrievedChunk("employee-handbook.md", "Employees get 18 working days.")


class FakeRetriever:
    """Returns canned chunks and remembers who asked."""

    def __init__(self, chunks: list[RetrievedChunk]) -> None:
        self.chunks = chunks
        self.calls: list[tuple[str, int]] = []

    def __call__(self, query: str, owner_id: int) -> list[RetrievedChunk]:
        self.calls.append((query, owner_id))
        return self.chunks


def test_answer_uses_overridden_dependencies(app_client: TestClient, fake_model):
    retriever = FakeRetriever([HANDBOOK])
    overrides = app_client.app.dependency_overrides
    overrides[get_retriever] = lambda: retriever
    overrides[get_chat_model] = lambda: fake_model("18 working days [1].")

    resp = app_client.post("/v1/answer", json={"question": "Leave?", "owner_id": 7})

    assert resp.status_code == 200
    assert resp.json() == {
        "text": "18 working days [1].",
        "citations": ["employee-handbook.md"],
    }
    assert retriever.calls == [("Leave?", 7)]  # scoped to the caller


def test_invalid_question_is_rejected_before_the_model_runs(
    app_client: TestClient, fake_model
):
    # An empty script: invoking this model would raise StopIteration.
    app_client.app.dependency_overrides[get_chat_model] = lambda: fake_model()
    resp = app_client.post("/v1/answer", json={"question": "?", "owner_id": 7})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["body", "question"]
