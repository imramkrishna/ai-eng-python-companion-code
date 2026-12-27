"""Run the hand-written loop against scripted OpenAI replies (no network)."""

import json
import logging
import textwrap

import httpx
from openai import OpenAI

from agents.manual_loop import run_agent
from agents.sql_tools import make_reader_engine

JAN = "WHERE date >= '2025-01-01' AND date < '2025-02-01'"


def reply(content: str | None = None, **calls: dict) -> dict:
    """A Chat Completions response whose message may request tool calls."""
    message: dict = {"role": "assistant", "content": content}
    if calls:
        message["tool_calls"] = [
            {"id": call_id, "type": "function", "function": {
                "name": args.pop("tool"), "arguments": json.dumps(args)}}
            for call_id, args in calls.items()
        ]
    return {"id": "chatcmpl-demo", "object": "chat.completion", "created": 0,
            "model": "gpt-5.4-mini",
            "choices": [{"index": 0, "message": message, "finish_reason": "stop"}]}


SCRIPT = [
    reply(c1={"tool": "describe_table", "table": "daily_city_stats"}),
    reply(c2={"tool": "run_sql", "sql": "SELECT city, round(avg(pm25), 1) AS pm25 "
              f"FROM daily_city_stats {JAN} GROUP BY city"}),
    reply(c3={"tool": "run_sql", "sql": "SELECT city, round(avg(pm25_mean), 1) AS "
              f"pm25 FROM daily_city_stats {JAN} GROUP BY city ORDER BY pm25 DESC"}),
    reply("January 2025 mean PM2.5 (µg/m³): Biratnagar 115.3, Bharatpur 104.8, "
          "Kathmandu 87.4, Dharan 73.8, Pokhara 50.2."),
]
requests: list[dict] = []


def fake_openai(request: httpx.Request) -> httpx.Response:
    requests.append(json.loads(request.content))  # what the SDK really sent
    return httpx.Response(200, json=SCRIPT[len(requests) - 1])


logging.basicConfig(level=logging.INFO, format="%(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
http = httpx.Client(transport=httpx.MockTransport(fake_openai))
client = OpenAI(api_key="test-key", http_client=http)

answer = run_agent(client, make_reader_engine(), "Rank cities by PM2.5 in January.")
print(f"\n{textwrap.fill(answer, 80)}\nmodel calls: {len(requests)}")
last = requests[-1]["messages"]
print("roles on the last call:", " ".join(m["role"] for m in last))
print("error the model saw:", last[5]["content"].splitlines()[0])
