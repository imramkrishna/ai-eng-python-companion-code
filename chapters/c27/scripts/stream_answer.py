"""Print an answer as it is generated, then report usage."""

import asyncio
import sys

from openai import AsyncOpenAI, OpenAI


def stream_openai(client: OpenAI, question: str, model: str) -> str:
    parts: list[str] = []
    with client.responses.stream(model=model, input=question) as stream:
        for event in stream:
            if event.type == "response.output_text.delta":
                print(event.delta, end="", flush=True)
                parts.append(event.delta)
        final = stream.get_final_response()  # the complete Response object
    print(f"\n[{final.usage.output_tokens} output tokens]")
    return "".join(parts)


async def stream_openai_async(client: AsyncOpenAI, question: str, model: str) -> str:
    parts: list[str] = []
    events = await client.responses.create(model=model, input=question, stream=True)
    async for event in events:
        if event.type == "response.output_text.delta":
            sys.stdout.write(event.delta)
            parts.append(event.delta)
        elif event.type == "response.completed":
            print(f"\n[{event.response.usage.output_tokens} output tokens]")
    return "".join(parts)


if __name__ == "__main__":
    question = "Explain winter smog in Kathmandu in three sentences."
    stream_openai(OpenAI(), question, "gpt-5.4-mini")
    asyncio.run(stream_openai_async(AsyncOpenAI(), question, "gpt-5.4-mini"))
