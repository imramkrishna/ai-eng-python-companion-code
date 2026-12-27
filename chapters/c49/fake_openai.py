"""A tiny OpenAI-compatible server that plays the judge model (port 8492).

It answers structured-output requests with a deterministic verdict based on word
overlap between the ANSWER and REFERENCE sections of the prompt. It exists so the
evaluation code runs end to end without a provider key.
"""

import json
import re
import time

from fastapi import FastAPI, Request

app = FastAPI()


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2}


def section(prompt: str, name: str) -> str:
    match = re.search(rf"{name}:\s*(.*?)(?:\n[A-Z]+:|\Z)", prompt, re.S)
    return match.group(1) if match else ""


@app.post("/v1/chat/completions")
async def chat(request: Request) -> dict:
    body = await request.json()
    prompt = body["messages"][-1]["content"]
    schema = body["response_format"]["json_schema"]["schema"]
    criterion = next(iter(schema["properties"]))
    choices = schema["properties"][criterion]["properties"]["label"]["enum"]
    answer, reference = section(prompt, "ANSWER"), section(prompt, "REFERENCE")
    overlap = len(words(answer) & words(reference)) / max(1, len(words(reference)))
    label = choices[0] if overlap >= 0.3 else choices[1]
    verdict = {criterion: {"explanation": f"overlap={overlap:.2f}", "label": label}}
    return {
        "id": "chatcmpl-fake",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": body["model"],
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": json.dumps(verdict)},
            }
        ],
        "usage": {"prompt_tokens": 120, "completion_tokens": 20, "total_tokens": 140},
    }
