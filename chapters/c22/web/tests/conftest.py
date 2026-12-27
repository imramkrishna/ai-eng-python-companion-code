import pytest
from django.core.files.base import ContentFile

from accounts.models import User
from documents.models import Document

PASSWORD = "correct-horse-42"


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    # Real hashing is slow on purpose; tests do not need that protection.
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def make_user(db):
    def _make(username: str, role: str = User.Role.VIEWER) -> User:
        return User.objects.create_user(username, password=PASSWORD, role=role)

    return _make


@pytest.fixture
def make_document(db):
    def _make(owner: User, title: str) -> Document:
        doc = Document(owner=owner, title=title)
        doc.file.save(f"{title}.md", ContentFile(b"# test\n"), save=True)
        return doc

    return _make
