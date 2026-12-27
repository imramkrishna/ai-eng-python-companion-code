import time

import httpx2
import openai
import pytest

from fake_llm import FakeLLM, openai_text
from resilient import LLMUnavailable, make_client, safe_answer

RATE_LIMITED = {"error": {"message": "Rate limit reached", "type": "requests"}}


def test_sdk_retries_429_and_honours_retry_after():
    fake = FakeLLM()
    fake.add_json(RATE_LIMITED, 429, {"retry-after-ms": "300"})
    fake.add_json(RATE_LIMITED, 429, {"retry-after-ms": "300"})
    fake.add_json(openai_text("ok"))
    client = make_client(api_key="test", http_client=fake.client())

    start = time.perf_counter()
    assert safe_answer(client, "hi", "gpt-5.4-mini") == "ok"
    assert len(fake.requests) == 3
    assert time.perf_counter() - start >= 0.6  # waited as instructed


def test_bad_request_is_not_retried():
    fake = FakeLLM()
    fake.add_json({"error": {"message": "Unknown model"}}, 400)
    client = make_client(api_key="test", http_client=fake.client())
    with pytest.raises(openai.BadRequestError):
        safe_answer(client, "hi", "no-such-model")
    assert len(fake.requests) == 1


def test_timeout_maps_to_llm_unavailable():
    def hang(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("read timed out", request=request)

    http = httpx2.Client(transport=httpx2.MockTransport(hang))
    client = make_client(api_key="test", http_client=http).with_options(max_retries=0)
    with pytest.raises(LLMUnavailable, match="timed out"):
        safe_answer(client, "hi", "gpt-5.4-mini")
