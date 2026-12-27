# Stand-in for Chapter 30's module: only the Answer model is needed here.
from typing import Any

from pydantic import BaseModel


class Answer(BaseModel):
    text: str
    citations: list[dict[str, Any]]
