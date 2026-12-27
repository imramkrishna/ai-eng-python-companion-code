from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .ui_chat import router

app = FastAPI(title="Atlas AI service (browser routes)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # the Next.js dev server
    allow_methods=["POST"],
    allow_headers=["authorization", "content-type"],
    allow_credentials=False,  # bearer tokens, not cookies
)
app.include_router(router)
