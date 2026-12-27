"""Client configuration and error handling for production model calls."""

import logging

import httpx2
import openai
from openai import OpenAI

log = logging.getLogger("atlas.llm")


def make_client(**kwargs) -> OpenAI:
    return OpenAI(
        timeout=httpx2.Timeout(60.0, connect=5.0),  # 5 s to connect, 60 s overall
        max_retries=3,  # 429, 408, 409 and 5xx, with backoff and jitter
        **kwargs,
    )


class LLMUnavailable(Exception):
    """The provider could not answer; the caller should degrade gracefully."""


def safe_answer(client: OpenAI, question: str, model: str) -> str:
    try:
        response = client.responses.create(model=model, input=question)
    except openai.APITimeoutError as exc:  # subclass of APIConnectionError
        raise LLMUnavailable("model timed out") from exc
    except openai.APIConnectionError as exc:
        raise LLMUnavailable("could not reach the provider") from exc
    except openai.RateLimitError as exc:  # still 429 after the SDK's retries
        log.warning("rate limited, request_id=%s", exc.request_id)
        raise LLMUnavailable("provider is rate limiting us") from exc
    except openai.APIStatusError as exc:  # any other non-2xx: a bug on our side
        log.error(
            "status=%s request_id=%s body=%s", exc.status_code, exc.request_id, exc.body
        )
        raise
    return response.output_text
