from pathlib import Path

from documents.ai_client import AIServiceClient, AIServiceError

# Absolute: the service resolves paths relative to ITS working directory.
PATH = str(Path("media/documents/2026/12/pipeline-runbook.md").resolve())
calls = [
    ("http://localhost:8251", "s3cret-dev-token", 3),  # healthy
    ("http://localhost:8251", "wrong-token", 3),  # permanent error
    ("http://localhost:8259", "s3cret-dev-token", 2),  # nothing listening
]
for url, token, attempts in calls:
    with AIServiceClient(url, token, attempts=attempts) as ai:
        try:
            print(ai.ingest(1, PATH, owner_id=1, request_id="demo-1"))
        except AIServiceError as exc:
            print(f"{type(exc).__name__}: {exc}")
