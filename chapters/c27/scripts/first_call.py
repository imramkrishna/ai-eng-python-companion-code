"""One question to an OpenAI model through the Responses API."""

import os

from openai import OpenAI

MODEL = os.environ.get("ATLAS_CHAT_MODEL", "gpt-5.4-mini")


def ask(client: OpenAI, question: str, model: str = MODEL) -> str:
    response = client.responses.create(
        model=model,
        instructions="You are Atlas, a concise assistant for Pulse Labs. "
        "Answer in at most three sentences.",
        input=question,
        max_output_tokens=300,
        temperature=0.2,
    )
    usage = response.usage
    print(f"[{response.model}] {usage.input_tokens} in / {usage.output_tokens} out")
    return response.output_text


if __name__ == "__main__":
    client = OpenAI()  # reads OPENAI_API_KEY from the environment
    print(ask(client, "What is PM2.5, in one paragraph?"))
