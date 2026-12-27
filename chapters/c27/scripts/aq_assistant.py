"""A hand-written tool-calling loop: the model asks, Python looks it up."""

import json
from collections.abc import Callable
from functools import cache
from pathlib import Path
from typing import Any

import pandas as pd
from openai import OpenAI

DATA = Path("data/pulse_hourly_2025.csv")
CITIES = ["Kathmandu", "Pokhara", "Biratnagar", "Bharatpur", "Dharan"]


@cache
def _hourly() -> pd.DataFrame:
    return pd.read_csv(DATA, parse_dates=["time"])


def get_air_quality(city: str, date: str) -> dict[str, Any]:
    """Daily PM2.5 summary for one city and one day of the Pulse sample."""
    df = _hourly()
    day = df[(df["city"] == city) & (df["time"].dt.date.astype(str) == date)]
    if day.empty:
        return {"error": f"no data for {city} on {date}"}
    pm = day["pm2_5"]
    return {
        "city": city,
        "date": date,
        "pm2_5_mean": round(float(pm.mean()), 1),
        "pm2_5_max": round(float(pm.max()), 1),
        "hours_with_data": int(pm.notna().sum()),
    }


TOOLS = [
    {
        "type": "function",
        "name": "get_air_quality",
        "description": "Daily PM2.5 (µg/m³) for a Pulse city on a date in 2025.",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "enum": CITIES},
                "date": {"type": "string", "description": "ISO date, YYYY-MM-DD"},
            },
            "required": ["city", "date"],
            "additionalProperties": False,
        },
        "strict": True,
    }
]
REGISTRY: dict[str, Callable[..., dict[str, Any]]] = {
    "get_air_quality": get_air_quality
}


def run_tool(name: str, arguments: str) -> str:
    """Execute one call; failures become data the model can read."""
    try:
        result = REGISTRY[name](**json.loads(arguments))
    except Exception as exc:  # unknown tool, bad JSON, bad arguments
        result = {"error": f"{type(exc).__name__}: {exc}"}
    return json.dumps(result)


def answer_with_tools(
    client: OpenAI, question: str, model: str, max_steps: int = 5
) -> str:
    conversation: list[Any] = [{"role": "user", "content": question}]
    for step in range(1, max_steps + 1):
        response = client.responses.create(
            model=model,
            instructions="Answer questions about Pulse air quality. "
            "Use the tool for any number you report.",
            input=conversation,
            tools=TOOLS,
        )
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text
        conversation += response.output  # keep the model's calls in the history
        for call in calls:
            output = run_tool(call.name, call.arguments)
            print(f"step {step}: {call.name}({call.arguments}) -> {output}")
            conversation.append(
                {
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": output,
                }
            )
    raise RuntimeError(f"no final answer after {max_steps} steps")


if __name__ == "__main__":
    question = "Was the air worse in Kathmandu or Pokhara on 2025-01-09?"
    print(answer_with_tools(OpenAI(), question, "gpt-5.4-mini"))
