"""Django's only doorway to the AI service."""

import uuid

import httpx
from django.conf import settings


class AtlasUnavailable(Exception):
    pass


def ask_atlas(question: str, owner_id: int) -> dict:
    headers = {
        "X-Service-Token": settings.ATLAS_SERVICE_TOKEN,
        "X-Request-ID": uuid.uuid4().hex,
    }
    try:
        resp = httpx.post(
            f"{settings.ATLAS_AI_URL}/v1/agent",
            json={"question": question, "owner_id": owner_id},
            headers=headers,
            timeout=httpx.Timeout(60.0, connect=3.0),
        )
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise AtlasUnavailable(str(exc)) from exc
    return resp.json()
