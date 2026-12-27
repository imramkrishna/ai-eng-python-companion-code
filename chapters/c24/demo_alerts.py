import logging
from pprint import pprint

from fastapi.testclient import TestClient

from pulse_api.main import app

logging.basicConfig(level=logging.INFO, format="  [log] %(message)s")
logging.getLogger("httpx2").setLevel(logging.WARNING)

with TestClient(app) as client:
    alert = {"city": "Kathmandu", "pm25_threshold": 55.5, "email": "Sita@PulseLabs.np"}
    r = client.post("/v1/alerts", json=alert)
    print("no token:", r.status_code, r.json(), r.headers["WWW-Authenticate"])

    form = {"username": "sita", "password": "monsoon-2025"}
    r = client.post("/v1/auth/token", data=form)  # form-encoded, per OAuth2
    token = r.json()["access_token"]
    print("token:", token[:40] + "...")
    auth = {"Authorization": f"Bearer {token}"}

    r = client.post("/v1/alerts", json=alert, headers=auth)
    created = r.json()
    print("created:", r.status_code, created["id"], created["city"], list(created))
    print("mine:", [a["id"] for a in client.get("/v1/alerts", headers=auth).json()])
    r = client.delete(f"/v1/alerts/{created['id']}", headers=auth)
    print("delete:", r.status_code)
    r = client.delete(f"/v1/alerts/{created['id']}", headers=auth)
    print("again:", r.status_code, r.headers["content-type"])
    pprint(r.json(), width=88)
    print("headers:", r.headers["X-Request-ID"], r.headers["Server-Timing"])
