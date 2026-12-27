import json

import httpx2

from fake_llm import chat_text
from services.atlas_ai.llm import get_chat_model
from services.atlas_ai.settings import AISettings


def test_get_chat_model_uses_settings_and_talks_openai_wire_format():
    seen: list[httpx2.Request] = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=chat_text("Namaste from a fake model."))

    settings = AISettings(
        chat_model="openai:llama3.2",
        llm_base_url="http://localhost:11434/v1",
        llm_api_key="ollama",
        max_output_tokens=256,
    )
    model = get_chat_model(
        settings=settings,
        http_client=httpx2.Client(transport=httpx2.MockTransport(handle)),
    )
    reply = model.invoke([("system", "Be brief."), ("user", "Say hello.")])

    assert reply.content == "Namaste from a fake model."
    assert reply.usage_metadata["total_tokens"] == 57
    assert str(seen[0].url) == "http://localhost:11434/v1/chat/completions"
    body = json.loads(seen[0].content)
    assert body["model"] == "llama3.2"
    assert body["max_completion_tokens"] == 256
