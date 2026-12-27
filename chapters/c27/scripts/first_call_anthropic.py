"""The same question through Anthropic's Messages API."""

import os

from anthropic import Anthropic

MODEL = os.environ.get("ATLAS_ANTHROPIC_MODEL", "claude-sonnet-5-5")


def ask(client: Anthropic, question: str, model: str = MODEL) -> str:
    message = client.messages.create(
        model=model,
        max_tokens=300,  # required: Anthropic makes you set an output budget
        system="You are Atlas, a concise assistant for Pulse Labs. "
        "Answer in at most three sentences.",
        messages=[{"role": "user", "content": question}],
    )
    usage = message.usage
    print(f"[{message.model}] {usage.input_tokens} in / {usage.output_tokens} out")
    print(f"stop_reason={message.stop_reason}")
    # content is a list of blocks; keep only the text ones
    return "".join(block.text for block in message.content if block.type == "text")


if __name__ == "__main__":
    client = Anthropic()  # reads ANTHROPIC_API_KEY
    print(ask(client, "What is PM2.5, in one paragraph?"))
