"""CORS for the Atlas AI service: only the Atlas front end may call it."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://atlas.pulselabs.example"],  # exact origins, no "*"
    allow_credentials=True,  # browser may send cookies / Authorization
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,  # browsers may cache the preflight answer for 10 minutes
)


@app.get("/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
