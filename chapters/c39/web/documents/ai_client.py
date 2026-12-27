"""HTTP client for the Atlas AI service (FastAPI), used by views and tasks."""

import logging
import random
import time
from dataclasses import dataclass
from typing import Self

import httpx
from django.conf import settings

log = logging.getLogger(__name__)
RETRYABLE_STATUS = {429, 502, 503, 504}


class AIServiceError(Exception):
    """The AI service rejected the request; retrying will not help."""


class AIServiceUnavailable(AIServiceError):
    """Timeout, connection failure or 5xx/429: worth retrying later."""


@dataclass(frozen=True)
class IngestResult:
    document_id: int
    chunks: int


class AIServiceClient:
    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        timeout: httpx.Timeout | None = None,
        attempts: int = 3,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.attempts = attempts
        self._http = httpx.Client(
            base_url=base_url,
            headers={"X-Service-Token": token},
            timeout=timeout or httpx.Timeout(30.0, connect=2.0),
            transport=transport,
        )

    @classmethod
    def from_settings(cls, **kwargs) -> "AIServiceClient":
        return cls(settings.ATLAS_AI_URL, settings.ATLAS_AI_SERVICE_TOKEN, **kwargs)

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _post(self, url: str, payload: dict, request_id: str | None) -> dict:
        headers = {"X-Request-ID": request_id} if request_id else {}
        for attempt in range(1, self.attempts + 1):
            try:
                resp = self._http.post(url, json=payload, headers=headers)
            except httpx.TransportError as exc:  # connect error, timeout, reset
                error: AIServiceError = AIServiceUnavailable(f"{url}: {exc!r}")
            else:
                if resp.status_code < 400:
                    return resp.json()
                detail = f"{url} -> {resp.status_code} {resp.text[:200]}"
                if resp.status_code not in RETRYABLE_STATUS:
                    raise AIServiceError(detail)
                error = AIServiceUnavailable(detail)
            if attempt == self.attempts:
                raise error
            delay = min(2 ** (attempt - 1), 8) * random.uniform(0.5, 1.0)
            log.warning("attempt %d failed (%s); retry in %.2fs", attempt, error, delay)
            time.sleep(delay)
        raise AssertionError("unreachable")

    def ingest(
        self, document_id: int, path: str, owner_id: int, request_id: str | None = None
    ) -> IngestResult:
        payload = {"document_id": document_id, "path": path, "owner_id": owner_id}
        data = self._post("/v1/ingest", payload, request_id)
        return IngestResult(document_id=data["document_id"], chunks=data["chunks"])
