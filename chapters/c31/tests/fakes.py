"""Offline stand-ins for chat models and embeddings."""

import hashlib
import math
import re
from collections.abc import Sequence
from typing import Any

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


class ToolFakeChatModel(GenericFakeChatModel):
    """GenericFakeChatModel that accepts bind_tools (for structured output)."""

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> "ToolFakeChatModel":
        return self


def scripted(*replies: str | AIMessage) -> ToolFakeChatModel:
    """A fake model that returns the given replies in order."""
    return ToolFakeChatModel(messages=iter(replies))


class HashingEmbeddings(Embeddings):
    """Bag-of-words vectors via feature hashing: crude, but similar texts match."""

    def __init__(self, size: int = 1536) -> None:
        self.size = size

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.size
        for word in re.findall(r"[a-z0-9.]+", text.lower()):
            digest = hashlib.md5(word.encode()).digest()
            vec[int.from_bytes(digest[:4], "little") % self.size] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)
