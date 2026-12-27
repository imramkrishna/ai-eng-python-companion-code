import httpx
import pytest

from documents import ai_client
from documents.ai_client import AIServiceClient, AIServiceError, AIServiceUnavailable


def make_client(statuses: list[int], seen: list[httpx.Request]) -> AIServiceClient:
    replies = iter(statuses)

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        status = next(replies)
        body = {"document_id": 7, "chunks": 12} if status == 200 else {"detail": "x"}
        return httpx.Response(status, json=body)

    return AIServiceClient(
        "http://ai.test", "tok", attempts=3, transport=httpx.MockTransport(handler)
    )


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(ai_client.time, "sleep", lambda s: None)


def test_retries_transient_errors_then_succeeds():
    seen: list[httpx.Request] = []
    client = make_client([503, 502, 200], seen)
    result = client.ingest(7, "/data/a.md", owner_id=1, request_id="abc123")
    assert result.chunks == 12
    assert len(seen) == 3
    assert seen[0].headers["X-Service-Token"] == "tok"
    assert seen[0].headers["X-Request-ID"] == "abc123"


def test_gives_up_after_attempts():
    client = make_client([503, 503, 503], [])
    with pytest.raises(AIServiceUnavailable):
        client.ingest(7, "/data/a.md", owner_id=1)


def test_client_errors_are_not_retried():
    seen: list[httpx.Request] = []
    client = make_client([401], seen)
    with pytest.raises(AIServiceError) as info:
        client.ingest(7, "/data/a.md", owner_id=1)
    assert not isinstance(info.value, AIServiceUnavailable)
    assert len(seen) == 1

