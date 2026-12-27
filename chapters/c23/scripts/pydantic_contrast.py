"""The DocumentSerializer rules, rewritten as Pydantic models."""

from pathlib import PurePath
from typing import Annotated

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



ok = DocumentIn(title="  AQI   guide ", filename="aqi-guide.md", size="5406")
print(ok)
print(ok.model_dump_json())

try:
    DocumentIn(title="x", filename="payload.exe", size=0)
except ValidationError as exc:
    for err in exc.errors():
        print(err["loc"], err["type"], "-", err["msg"])
