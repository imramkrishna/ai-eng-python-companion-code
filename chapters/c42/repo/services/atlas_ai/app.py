import os

from fastapi import FastAPI

app = FastAPI(title="atlas-ai")
RELEASE = os.environ.get("ATLAS_RELEASE", "dev")


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok", "release": RELEASE}
