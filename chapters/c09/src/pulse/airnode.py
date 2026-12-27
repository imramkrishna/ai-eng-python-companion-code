"""Client for AirNode Cloud, a (fictional) vendor API for Pulse Labs' own sensors."""

import time
from collections.abc import Generator, Iterator

import httpx


class ClientCredentialsAuth(httpx.Auth):
    """OAuth 2.0 client-credentials flow: fetch, cache and refresh a bearer token."""

    requires_response_body = True  # we read the token response's JSON

    def __init__(self, token_url: str, client_id: str, client_secret: str) -> None:
        self._token_url = token_url
        self._form = {"grant_type": "client_credentials",
                      "client_id": client_id, "client_secret": client_secret}
        self._token: str | None = None
        self._expires_at = 0.0

    def auth_flow(
        self, request: httpx.Request
    ) -> Generator[httpx.Request, httpx.Response, None]:
        if self._token is None or time.monotonic() >= self._expires_at:
            yield from self._refresh()
        request.headers["Authorization"] = f"Bearer {self._token}"
        response = yield request
        if response.status_code == 401:  # revoked early: refresh once and replay
            yield from self._refresh()
            request.headers["Authorization"] = f"Bearer {self._token}"
            yield request

    def _refresh(self) -> Generator[httpx.Request, httpx.Response, None]:
        response = yield httpx.Request("POST", self._token_url, data=self._form)
        response.raise_for_status()
        body = response.json()
        self._token = body["access_token"]
        # renew a minute early so a token never expires mid-request
        self._expires_at = time.monotonic() + body["expires_in"] - 60


def iter_readings(
    client: httpx.Client, site: str, *, page_size: int = 100
) -> Iterator[dict]:
    """Yield every reading for `site`, following the API's cursor pagination."""
    params: dict[str, str | int] = {"site": site, "limit": page_size}
    while True:
        response = client.get("/v2/readings", params=params)
        response.raise_for_status()
        page = response.json()
        yield from page["data"]
        cursor = page.get("next_cursor")
        if not cursor:  # null or missing: that was the last page
            return
        params = {**params, "cursor": cursor}
