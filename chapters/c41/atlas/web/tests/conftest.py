import pytest
from django.core.files.base import ContentFile
from rest_framework.test import APIClient

from accounts.models import User
from documents.models import Document

PASSWORD = "correct-horse-42"


@pytest.fixture(autouse=True)
def fast_hasher_and_media(settings, tmp_path):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    settings.MEDIA_ROOT = tmp_path / "media"  # uploads vanish with the test


@pytest.fixture
def make_user(db):
    counter = iter(range(1, 10_000))

    def _make(username: str | None = None, **fields) -> User:
        username = username or f"user{next(counter)}"
        return User.objects.create_user(username, password=PASSWORD, **fields)

    return _make


@pytest.fixture
def make_document(db, make_user):
    def _make(owner: User | None = None, title: str = "AQI guide", **fields):
        doc = Document(owner=owner or make_user(), title=title, **fields)
        doc.file.save("aqi-guide.md", ContentFile(b"# AQI\nGood: 0-9.0\n"))
        return doc

    return _make


@pytest.fixture
def api_for():
    """Factory: an APIClient already authenticated as the given user."""

    def _client(user: User) -> APIClient:
        client = APIClient()
        client.force_authenticate(user)
        return client

    return _client
