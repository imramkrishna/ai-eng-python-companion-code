"""Fake AirNode Cloud: an OAuth token endpoint plus a cursor-paginated API."""

import base64
import json
from datetime import datetime, timedelta

import httpx

READINGS = [
    {"ts": (datetime(2025, 12, 1) + timedelta(minutes=10 * i)).isoformat(),
     "pm2_5": round(40 + (i * 7) % 23 + 0.1 * i, 1)}
    for i in range(250)
]


class FakeAirNode:
    def __init__(self) -> None:
        self.log: list[str] = []
        self.issued = 0
        self.revoked: set[str] = set()

    def __call__(self, request: httpx.Request) -> httpx.Response:
        response = self._route(request)
        self.log.append(f"{request.method} {request.url.path} "
                        f"{request.url.query.decode()} -> {response.status_code}")
        return response

    def _route(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/oauth/token":
            form = dict(x.split("=") for x in request.content.decode().split("&"))
            if form.get("client_secret") != "s3cret":
                return httpx.Response(401, json={"error": "invalid_client"})
            self.issued += 1
            return httpx.Response(200, json={"access_token": f"tok-{self.issued}",
                                             "token_type": "Bearer",
                                             "expires_in": 3600})
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        if not token.startswith("tok-") or token in self.revoked:
            return httpx.Response(401, json={"error": "invalid_token"})
        limit = int(request.url.params.get("limit", 100))
        cursor = request.url.params.get("cursor")
        offset = json.loads(base64.urlsafe_b64decode(cursor))["o"] if cursor else 0
        page = READINGS[offset:offset + limit]
        nxt = offset + limit
        next_cursor = (base64.urlsafe_b64encode(json.dumps({"o": nxt}).encode())
                       .decode() if nxt < len(READINGS) else None)
        return httpx.Response(200, json={"data": page, "next_cursor": next_cursor})
