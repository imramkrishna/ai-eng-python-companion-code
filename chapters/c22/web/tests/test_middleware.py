import pytest
from django.test import Client

import documents.views

pytestmark = pytest.mark.django_db


def test_every_response_carries_a_request_id(client):
    response = client.get("/accounts/login/", headers={"X-Request-ID": "abc123"})
    assert response["X-Request-ID"] == "abc123"
    assert len(client.get("/accounts/login/")["X-Request-ID"]) == 32


def test_api_404_is_json(client, make_user):
    client.force_login(make_user("asha"))
    response = client.get("/api/v1/documents/999999/")
    assert response.status_code == 404
    assert response.json()["error"] == "Not found."


def test_api_crash_is_json_not_html(client, make_user, monkeypatch):
    def boom(user, pk):
        raise RuntimeError("vector store unreachable")

    monkeypatch.setattr(documents.views, "get_document_for", boom)
    client.raise_request_exception = False
    client.force_login(make_user("asha"))
    response = client.get("/api/v1/documents/1/")
    assert response.status_code == 500
    assert response["Content-Type"] == "application/json"
    assert response.json()["request_id"] == response["X-Request-ID"]


def test_security_headers_present(client):
    response = client.get("/accounts/login/")
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Referrer-Policy"] == "same-origin"
    assert response["X-Frame-Options"] == "DENY"
    assert response["Cross-Origin-Opener-Policy"] == "same-origin"


def test_post_without_csrf_token_is_rejected(make_user):
    make_user("asha")
    csrf_client = Client(enforce_csrf_checks=True)
    response = csrf_client.post(
        "/accounts/login/", {"username": "asha", "password": "correct-horse-42"}
    )
    assert response.status_code == 403
