"""Send preflights and simple requests the way a browser would."""

import httpx
from fastapi.testclient import TestClient

from cors_app import app

client = TestClient(app)
GOOD, EVIL = "https://atlas.pulselabs.example", "https://evil.example"
PREFLIGHT = {
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "authorization,content-type",
}


def show(label: str, response: httpx.Response) -> None:
    origin = response.headers.get("access-control-allow-origin", "(none)")
    print(f"{label}: {response.status_code} {response.text!r}")
    print(f"    allow-origin: {origin}")


good, evil = {"Origin": GOOD} | PREFLIGHT, {"Origin": EVIL} | PREFLIGHT
show("preflight good", client.options("/v1/health", headers=good))
show("preflight evil", client.options("/v1/health", headers=evil))
show("GET from evil ", client.get("/v1/health", headers={"Origin": EVIL}))
