"""Drive the hand-written loop with scripted OpenAI responses (no network)."""

import json
import logging

import httpx
from openai import OpenAI

from agents.manual_loop import run_agent
from agents.sql_tools import make_reader_engine


def tool_call(call_id: str, name: str, **args: str) -> dict:
    fn = {"name": name, "arguments": json.dumps(args)}
    return {"id": call_id, "type": "function", "function": fn}


def completion(message: dict) -> dict:
    return {
        "id": "chatcmpl-demo",
        "object": "chat.completion",
        "created": 0,
        "model": "gpt-5.4-mini",
        "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
    }


SCRIPT = [
    {
        "role": "assistant",
        "content": None,
        "tool_calls": [tool_call("c1", "describe_table", table="daily_city_stats")],
    },
    {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            tool_call(
                "c2",
                "run_sql",
                sql=(
                    "SELECT city, round(avg(pm25), 1) AS pm25 FROM daily_city_stats "
                    "WHERE date >= '2025-01-01' AND date < '2025-02-01' GROUP BY city"
                ),
            )
        ],
    },
    {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            tool_call(
                "c3",
                "run_sql",
                sql=(
                    "SELECT city, round(avg(pm25_mean), 1) AS pm25 FROM daily_city_stats "
                    "WHERE date >= '2025-01-01' AND date < '2025-02-01' "
                    "GROUP BY city ORDER BY pm25 DESC"
                ),
            )
        ],
    },
    {
        "role": "assistant",
        "content": (
            "January 2025 average PM2.5 (µg/m³): Biratnagar 115.3, Bharatpur 104.8, "
            "Kathmandu 87.4, Dharan 73.8, Pokhara 50.2."
        ),
    },
]
sent: list[dict] = []


def handler(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content)
    sent.append(body)
    return httpx.Response(200, json=completion(SCRIPT[len(sent) - 1]))


logging.basicConfig(level=logging.INFO, format="%(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
client = OpenAI(
    api_key="test", http_client=httpx.Client(transport=httpx.MockTransport(handler))
)
answer = run_agent(
    client, make_reader_engine(), "Rank the cities by PM2.5 in January 2025."
)
print("ANSWER:", answer)
print("model calls:", len(sent))
for m in sent[-1]["messages"][2:]:
    print(m["role"], "->", (m.get("content") or "")[:70].replace("\n", " / "))
