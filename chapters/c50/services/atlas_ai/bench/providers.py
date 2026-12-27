"""One streaming interface over Ollama, OpenAI, Anthropic and Gemini."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol

import anthropic
import ollama
import openai
from google import genai
from google.genai import types


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class Delta:
    text: str


StreamEvent = Delta | Usage


class Provider(Protocol):
    name: str  # e.g. "ollama", "openai"

    def stream(
        self, model: str, system: str, prompt: str, max_tokens: int
    ) -> Iterator[StreamEvent]: ...


class OllamaProvider:
    """Ollama's native API: NDJSON stream, server-side timings in the last chunk."""

    name = "ollama"

    def __init__(self, host: str = "http://localhost:11434", num_ctx: int = 8192):
        self.client = ollama.Client(host=host, timeout=300)
        self.num_ctx = num_ctx
        self.server_timings: dict[str, int] = {}

    def stream(self, model, system, prompt, max_tokens):
        chunks = self.client.chat(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            stream=True,
            options={
                "temperature": 0,
                "num_predict": max_tokens,
                "num_ctx": self.num_ctx,
            },
            keep_alive="30m",
        )
        for chunk in chunks:
            if chunk.message.content:
                yield Delta(chunk.message.content)
            if chunk.done:
                self.server_timings = {
                    "load_ns": chunk.load_duration or 0,
                    "prompt_eval_ns": chunk.prompt_eval_duration or 0,
                    "eval_ns": chunk.eval_duration or 0,
                }
                yield Usage(chunk.prompt_eval_count or 0, chunk.eval_count or 0)


class OpenAIProvider:
    """Chat Completions streaming: OpenAI itself, or any compatible server."""

    def __init__(self, name: str = "openai", **client_kwargs):
        self.name = name
        self.client = openai.OpenAI(**client_kwargs)

    def stream(self, model, system, prompt, max_tokens):
        chunks = self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            max_completion_tokens=max_tokens,
            stream=True,
            stream_options={"include_usage": True},  # usage arrives in a last chunk
        )
        for chunk in chunks:
            if chunk.choices and chunk.choices[0].delta.content:
                yield Delta(chunk.choices[0].delta.content)
            if chunk.usage:
                yield Usage(chunk.usage.prompt_tokens, chunk.usage.completion_tokens)


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, **client_kwargs):
        self.client = anthropic.Anthropic(**client_kwargs)

    def stream(self, model, system, prompt, max_tokens):
        with self.client.messages.stream(
            model=model,
            system=system,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
        ) as stream:
            for text in stream.text_stream:
                yield Delta(text)
            usage = stream.get_final_message().usage
        yield Usage(usage.input_tokens, usage.output_tokens)


class GeminiProvider:
    name = "google"

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        options = types.HttpOptions(base_url=base_url) if base_url else None
        self.client = genai.Client(api_key=api_key, http_options=options)

    def stream(self, model, system, prompt, max_tokens):
        config = types.GenerateContentConfig(
            system_instruction=system, max_output_tokens=max_tokens, temperature=0
        )
        usage = None
        for chunk in self.client.models.generate_content_stream(
            model=model, contents=prompt, config=config
        ):
            if chunk.text:
                yield Delta(chunk.text)
            usage = chunk.usage_metadata or usage  # cumulative; keep the latest
        if usage:
            out = (usage.candidates_token_count or 0) + (
                usage.thoughts_token_count or 0
            )
            yield Usage(usage.prompt_token_count or 0, out)
