"""A provider-neutral interface you own, without LangChain."""

from dataclasses import dataclass
from typing import Protocol

from openai import OpenAI


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int
    output_tokens: int


class ChatClient(Protocol):
    def complete(
        self, system: str, user: str, max_tokens: int = 1024
    ) -> Completion: ...


@dataclass
class OpenAIChat:
    client: OpenAI
    model: str

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> Completion:
        r = self.client.responses.create(
            model=self.model,
            instructions=system,
            input=user,
            max_output_tokens=max_tokens,
        )
        return Completion(r.output_text, r.usage.input_tokens, r.usage.output_tokens)


def summarize(chat: ChatClient, report: str) -> str:
    """Business code depends on the Protocol, not on a vendor."""
    return chat.complete("Summarize for a busy manager.", report).text
