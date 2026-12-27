"""Helpers for driving the Atlas API in-process with DRF's APIClient."""

import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "web"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")

import django  # noqa: E402

django.setup()

from django.db import connection  # noqa: E402
from rest_framework.test import APIClient  # noqa: E402

from accounts.models import User  # noqa: E402

DOCS_DIR = ROOT / "data" / "docs"
PASSWORD = "correct-horse-42"


def reset() -> None:
    """Demo only: empty the Atlas tables and create two users."""
    with connection.cursor() as cur:
        cur.execute(
            "TRUNCATE accounts_user, documents_document, chat_conversation,"
            " chat_message RESTART IDENTITY CASCADE"
        )
    shutil.rmtree(ROOT / "web" / "media", ignore_errors=True)
    User.objects.create_user("asha", password=PASSWORD, role=User.Role.ANALYST)
    User.objects.create_user("bikash", password=PASSWORD, role=User.Role.VIEWER)


def login(username: str) -> APIClient:
    """Obtain a JWT pair and return a client that sends the access token."""
    client = APIClient()
    resp = client.post(
        "/api/v1/auth/token/", {"username": username, "password": PASSWORD}
    )
    assert resp.status_code == 200, resp.content
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.json()['access']}")
    return client


def upload(client: APIClient, name: str):
    with open(DOCS_DIR / name, "rb") as fh:
        return client.post("/api/v1/documents/", {"file": fh}, format="multipart")


def show(resp, keys: list[str] | None = None) -> None:
    print(resp.status_code, resp.headers.get("Content-Type"))
    if resp.content:
        data = resp.json()
        if keys:
            data = {k: data[k] for k in keys}
        print(json.dumps(data, indent=2))
