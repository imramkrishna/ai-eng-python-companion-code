import logging
import secrets
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from pydantic import BaseModel

from .settings import Settings, get_settings

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("atlas_ai")
app = FastAPI(title="Atlas AI service")
calls = {"ingest": 0}


class IngestRequest(BaseModel):
    document_id: int
    path: str
    owner_id: int


class IngestResponse(BaseModel):
    document_id: int
    chunks: int


def require_service_token(
    settings: Annotated[Settings, Depends(get_settings)],
    x_service_token: Annotated[str | None, Header()] = None,
) -> None:
    expected = settings.service_token.encode()
    if not secrets.compare_digest((x_service_token or "").encode(), expected):
        raise HTTPException(status_code=401, detail="invalid service token")


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/v1/ingest",
    response_model=IngestResponse,
    dependencies=[Depends(require_service_token)],
)
def ingest(
    body: IngestRequest,
    request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
) -> IngestResponse:
    rid = request.headers.get("x-request-id", "-")
    calls["ingest"] += 1
    if calls["ingest"] <= settings.fail_first:
        log.info("rid=%s ingest doc=%s -> 503 (simulated)", rid, body.document_id)
        raise HTTPException(status_code=503, detail="embedding provider busy")
    path = Path(body.path)
    if not path.is_file():
        raise HTTPException(status_code=422, detail=f"no such file: {path.name}")
    text = path.read_text(encoding="utf-8")
    # Stand-in for rag.ingest.ingest_document(): one chunk per blank-line paragraph.
    chunks = [p for p in text.split("\n\n") if p.strip()]
    log.info("rid=%s ingest doc=%s chunks=%d", rid, body.document_id, len(chunks))
    return IngestResponse(document_id=body.document_id, chunks=len(chunks))
