"""Drive the webhook app the way GitHub and a maintainer would."""

import hashlib
import hmac
import json

from fastapi.testclient import TestClient

from prtriage.webhook import app

SECRET = b"dev-webhook-secret"
APPROVER = {"Authorization": "Bearer dev-approver-token"}
event = {
    "action": "opened",
    "number": 41,
    "pull_request": {"number": 41, "draft": False, "head": {"sha": "a1f3c9e"}},
    "repository": {"full_name": "pulselabs/pulse"},
}
body = json.dumps(event).encode()
signature = "sha256=" + hmac.new(SECRET, body, hashlib.sha256).hexdigest()


def deliver(sig: str, delivery: str) -> str:
    headers = {
        "X-GitHub-Event": "pull_request",
        "X-GitHub-Delivery": delivery,
        "X-Hub-Signature-256": sig,
        "Content-Type": "application/json",
    }
    r = client.post("/webhooks/github", content=body, headers=headers)
    data = r.json()
    return f"{r.status_code} {data.get('status', data.get('detail'))}"


with TestClient(app) as client:
    print("forged:   ", deliver("sha256=" + "0" * 64, "d-1"))
    print("delivery: ", deliver(signature, "d-2"))
    print("redeliver:", deliver(signature, "d-3"))

    run = client.get("/triage/pending", headers=APPROVER).json()[0]
    print("pending:  ", run["id"], run["request"]["proposal"]["labels"])
    by_author = {"action": "approve", "approver": "anjali-dev"}
    r = client.post(f"/triage/{run['id']}/decision", json=by_author, headers=APPROVER)
    print("author:   ", r.status_code, r.json()["detail"])
    ok = {"action": "approve", "approver": "ram-y"}
    r = client.post(f"/triage/{run['id']}/decision", json=ok, headers=APPROVER)
    print("approve:  ", r.status_code, r.json()["status"], r.json()["applied"])
    r = client.post(f"/triage/{run['id']}/decision", json=ok, headers=APPROVER)
    print("again:    ", r.status_code)
