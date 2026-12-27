"""Acceptance tests for the walking skeleton, run against the live services."""

import httpx
import pytest

WEB = "http://127.0.0.1:8000/api/v1"
AI = "http://127.0.0.1:8001"


def login(name: str) -> httpx.Client:
    client = httpx.Client(base_url=WEB, timeout=90)
    creds = {"username": name, "password": "demo-pass-123"}
    token = client.post("/auth/token/", json=creds).raise_for_status().json()
    client.headers["Authorization"] = f"Bearer {token['access']}"
    return client


def ask(client: httpx.Client, question: str, conv_id: int | None = None) -> dict:
    if conv_id is None:
        conv_id = client.post("/conversations/", json={}).json()["id"]
    resp = client.post(
        f"/conversations/{conv_id}/messages/", json={"content": question}
    )
    return {"status": resp.status_code, **resp.json()}


@pytest.fixture(scope="module")
def asha():
    client = login("asha")
    yield client
    client.close()


@pytest.fixture(scope="module")
def bikash():
    client = login("bikash")
    yield client
    client.close()


def test_docs_answer_is_cited(asha):
    reply = ask(asha, "How does Pulse compute the daily category?")
    assert reply["route"] == "docs"
    assert "18 valid hourly values" in reply["content"]
    assert [c["source"] for c in reply["citations"]] == ["aqi-guide.md"]


def test_data_answer_comes_from_the_warehouse(asha):
    reply = ask(asha, "Which city had the worst average PM2.5 in March 2025?")
    assert reply["route"] == "data"
    assert reply["content"].startswith("Biratnagar")


def test_unknown_topic_abstains(asha):
    reply = ask(asha, "What is the dress code for the Kathmandu office?")
    assert reply["content"].startswith("I don't know")
    assert reply["citations"] == []


def test_documents_are_per_owner(bikash):
    reply = ask(bikash, "How does Pulse compute the daily category?")
    assert reply["content"].startswith("I don't know")  # asha's docs stay hers


def test_conversations_are_per_owner(asha, bikash):
    conv_id = asha.post("/conversations/", json={}).json()["id"]
    assert ask(bikash, "hello there", conv_id)["status"] == 404


def test_ai_service_rejects_missing_token():
    resp = httpx.post(f"{AI}/v1/agent", json={"question": "hi?", "owner_id": 1})
    assert resp.status_code == 401
