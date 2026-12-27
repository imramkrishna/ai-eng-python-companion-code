import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from accounts.models import User
from chat.models import Conversation

pytestmark = pytest.mark.django_db


@pytest.fixture
def asha() -> APIClient:
    user = User.objects.create_user("asha", password="pw-asha-123")
    client = APIClient()
    client.force_authenticate(user)  # skip JWT: we test the resources here
    return client


@pytest.fixture
def bikash() -> APIClient:
    client = APIClient()
    client.force_authenticate(User.objects.create_user("bikash", password="pw-b-123"))
    return client


def upload(client: APIClient, name: str = "aqi-guide.md"):
    file = SimpleUploadedFile(name, b"# AQI\nGood: 0-9.0", content_type="text/markdown")
    return client.post("/api/v1/documents/", {"file": file}, format="multipart")


def test_requires_authentication() -> None:
    resp = APIClient().get("/api/v1/documents/")
    assert resp.status_code == 401
    assert resp["Content-Type"] == "application/problem+json"


def test_upload_sets_owner_and_defaults_title(asha: APIClient) -> None:
    resp = upload(asha)
    assert resp.status_code == 201
    assert resp.data["owner"] == "asha"
    assert resp.data["title"] == "Aqi Guide"
    assert resp.data["status"] == "uploaded"
    assert resp["Location"].endswith(f"/api/v1/documents/{resp.data['id']}/")


def test_documents_are_private(asha: APIClient, bikash: APIClient) -> None:
    doc_id = upload(asha).data["id"]
    assert bikash.get(f"/api/v1/documents/{doc_id}/").status_code == 404
    assert bikash.delete(f"/api/v1/documents/{doc_id}/").status_code == 404
    assert bikash.get("/api/v1/documents/").data["count"] == 0


def test_conversation_with_first_message(asha: APIClient) -> None:
    resp = asha.post(
        "/api/v1/conversations/", {"title": "Smog", "first_message": "Why?"}
    )
    assert resp.status_code == 201
    msgs = asha.get(resp.data["messages_url"]).data["results"]
    assert [(m["role"], m["content"]) for m in msgs] == [("user", "Why?")]


def test_cannot_post_into_someone_elses_conversation(
    asha: APIClient, bikash: APIClient
) -> None:
    owner = User.objects.get(username="asha")
    conv = Conversation.objects.create(owner=owner, title="t")
    url = f"/api/v1/conversations/{conv.pk}/messages/"
    assert bikash.post(url, {"content": "hi"}).status_code == 404
    assert conv.messages.count() == 0
