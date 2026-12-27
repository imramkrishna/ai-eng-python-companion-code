"""Offline stand-ins: a chat model with realistic latency and usage."""

import time
from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatResult


class SlowFakeChat(GenericFakeChatModel):
    latency_s: float = 0.9
    error: Exception | None = None  # set to simulate a failing provider

    def _generate(self, *args: Any, **kwargs: Any) -> ChatResult:
        time.sleep(self.latency_s)
        if self.error is not None:
            raise self.error
        return super()._generate(*args, **kwargs)


def fake_chat_model(
    text: str = "Restart the ingest worker, then backfill.",
    tokens_in: int = 1830,
    tokens_out: int = 96,
) -> SlowFakeChat:
    usage = {
        "input_tokens": tokens_in,
        "output_tokens": tokens_out,
        "total_tokens": tokens_in + tokens_out,
    }
    return SlowFakeChat(messages=iter([AIMessage(content=text, usage_metadata=usage)]))
