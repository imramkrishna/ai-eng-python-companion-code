"""Drive the AI service in-process, with offline models and the c30 database."""

import json
import os
import textwrap

os.environ["ATLAS_DATABASE_URL"] = "postgresql://postgres:postgres@localhost:5432/c30"

from fastapi.testclient import TestClient

from services.atlas_ai.app import app, get_embedder, get_rag
from services.atlas_ai.rag.answer import RagPipeline
from tests.fakes import ExtractiveFakeChatModel, HashingEmbeddings

app.dependency_overrides[get_embedder] = HashingEmbeddings
app.dependency_overrides[get_rag] = lambda: RagPipeline(
    model=ExtractiveFakeChatModel(), embeddings=HashingEmbeddings(), min_similarity=0.05
)
HEADERS = {"X-Service-Token": "dev-service-token"}

with TestClient(app) as client:
    r = client.post(
        "/v1/ingest",
        headers=HEADERS,
        json={"document_id": 6, "path": "data/docs/pipeline-runbook.md", "owner_id": 1},
    )
    print(r.status_code, r.json())

    question = {"question": "How often must API keys be rotated?", "owner_id": 1}
    with client.stream("POST", "/v1/ask", headers=HEADERS, json=question) as r:
        print(r.status_code, r.headers["content-type"])
        lines = [line for line in r.iter_lines() if line]
    print(*lines[:4], "...", *lines[-4:-2], sep="\n")
    answer = json.loads(lines[-1].removeprefix("data: "))
    print(textwrap.fill(f"answer: {answer['text']}", width=80))
    print("abstained:", answer["abstained"])
    for c in answer["citations"]:
        print(
            f"  [{c['n']}] doc {c['document_id']} chunk {c['chunk_index']} "
            f"{c['source']} > {c['section']}"
        )
