"""Walk one question through the whole stack: JWT -> Django -> FastAPI -> graph."""

import sys
from textwrap import fill

import httpx

WEB = "http://127.0.0.1:8000/api/v1"
QUESTION = " ".join(sys.argv[1:]) or "How does Pulse compute the daily category?"

with httpx.Client(base_url=WEB, timeout=90) as web:
    creds = {"username": "asha", "password": "demo-pass-123"}
    token = web.post("/auth/token/", json=creds).raise_for_status().json()["access"]
    web.headers["Authorization"] = f"Bearer {token}"
    conv = web.post("/conversations/", json={"title": "March check"}).json()
    resp = web.post(
        f"/conversations/{conv['id']}/messages/", json={"content": QUESTION}
    )
    if resp.status_code != 201:
        sys.exit(f"FAILED {resp.status_code}: {resp.text}")
    reply = resp.json()

print(fill(f"Q: {QUESTION}", width=84), end="\n\n")
for para in reply["content"].split("\n\n"):
    print(fill(para, width=84), end="\n\n")
for c in reply["citations"]:
    print(f"[{c['n']}] {c['source']} (chunk {c['chunk_index']})")
print("route:", reply["route"], "| trace:", " -> ".join(reply["trace"]))
