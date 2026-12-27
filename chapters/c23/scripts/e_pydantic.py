"""The same validation rules as MessageSerializer/DocumentSerializer, in Pydantic."""

from datetime import datetime
from pathlib import PurePath
from typing import Annotated, Literal

from pydantic import BaseModel, Field, ValidationError, field_validator

ALLOWED_SUFFIXES = {".md", ".txt", ".pdf"}


class DocumentIn(BaseModel):
    title: Annotated[str, Field(min_length=3, max_length=200)]
    filename: str
    size: Annotated[int, Field(gt=0, le=5 * 1024 * 1024)]

    @field_validator("title", mode="before")
    @classmethod
    def collapse_whitespace(cls, value: str) -> str:
        return " ".join(str(value).split())

    @field_validator("filename")
    @classmethod
    def allowed_suffix(cls, value: str) -> str:
        suffix = PurePath(value).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise ValueError(f"unsupported type {suffix!r}")
        return value


class DocumentOut(BaseModel):
    id: int
    title: str
    status: Literal["uploaded", "processing", "ready", "failed"]
    created_at: datetime


ok = DocumentIn(title="  AQI   guide ", filename="aqi-guide.md", size="5406")
print(ok)
print(ok.model_dump_json())

try:
    DocumentIn(title="x", filename="payload.exe", size=0)
except ValidationError as exc:
    for err in exc.errors():
        print(err["loc"], err["type"], "-", err["msg"])

out = DocumentOut.model_validate(
    {
        "id": 1,
        "title": "AQI Guide",
        "status": "ready",
        "created_at": "2026-12-06T10:00Z",
    }
)
print(repr(out.created_at))
print(DocumentOut.model_json_schema()["properties"]["status"])
