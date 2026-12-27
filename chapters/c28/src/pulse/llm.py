"""The one place Pulse talks to an LLM provider."""

import os

from openai import OpenAI

from pulse.narrative import Generate

DEFAULT_MODEL = "openai:gpt-5.4-mini"  # configure via PULSE_LLM_MODEL, never hard-code


def openai_generate(client: OpenAI | None = None, model: str | None = None) -> Generate:
    client = client or OpenAI()  # reads OPENAI_API_KEY from the environment
    model = (model or os.environ.get("PULSE_LLM_MODEL", DEFAULT_MODEL)).removeprefix(
        "openai:"
    )

    def generate(system: str, user: str) -> str:
        response = client.responses.create(
            model=model,
            instructions=system,  # the system prompt
            input=user,
            max_output_tokens=1200,  # room for reasoning tokens plus ~180 words
            store=False,  # report data does not need to live on the provider
        )
        return response.output_text

    return generate
