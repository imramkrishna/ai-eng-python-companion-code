"""A tool-calling agent loop written by hand with the OpenAI SDK."""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Callable
from typing import Any

from openai import OpenAI
from sqlalchemy import Engine
from sqlalchemy.exc import DBAPIError

from agents.sql_tools import UnsafeQueryError, describe_table, list_tables, run_sql

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are Pulse Analyst. Answer questions about Nepali air quality and weather "
    "by querying the Postgres warehouse with the tools. Inspect tables before "
    "querying them. Never guess numbers; cite the figures your queries return."
)

def function_tool(name: str, description: str, **args: str) -> dict[str, Any]:
    """OpenAI tool schema for a function whose arguments are all strings."""
    properties = {arg: {"type": "string", "description": d} for arg, d in args.items()}
    parameters = {"type": "object", "properties": properties, "required": list(args)}
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": parameters,
        },
    }


TOOLS = [
    function_tool("list_tables", "List the warehouse tables you can query."),
    function_tool(
        "describe_table",
        "Show columns, types and sample rows of one table.",
        table="Table name as returned by list_tables.",
    ),
    function_tool(
        "run_sql",
        "Run ONE read-only PostgreSQL SELECT. Results are capped at 50 rows.",
        sql="A single SELECT statement.",
    ),
]


class StepLimitExceeded(RuntimeError):
    """The model kept calling tools past the step budget."""


def make_dispatch(engine: Engine) -> dict[str, Callable[..., str]]:
    return {
        "list_tables": lambda: list_tables(),
        "describe_table": lambda table: describe_table(engine, table),
        "run_sql": lambda sql: run_sql(engine, sql),
    }


def execute_tool(dispatch: dict[str, Callable[..., str]], name: str, raw: str) -> str:
    """Run one tool call; every failure becomes a message the model can read."""
    if name not in dispatch:
        return f"Error: unknown tool {name!r}."
    try:
        args = json.loads(raw or "{}")
        return dispatch[name](**args)
    except (json.JSONDecodeError, TypeError) as exc:
        return f"Error: bad arguments for {name}: {exc}"
    except UnsafeQueryError as exc:
        return f"Error: {exc}"
    except DBAPIError as exc:
        return f"Error: database rejected the query: {exc.orig}"


def run_agent(
    client: OpenAI, engine: Engine, question: str, *, max_steps: int = 6
) -> str:
    model = os.environ.get("PULSE_AGENT_MODEL", "gpt-5.4-mini")
    dispatch = make_dispatch(engine)
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    for step in range(1, max_steps + 1):
        response = client.chat.completions.create(
            model=model, messages=messages, tools=TOOLS
        )
        message = response.choices[0].message
        messages.append(message.model_dump(exclude_none=True))
        if not message.tool_calls:  # the model chose to answer: we are done
            return message.content or ""
        for call in message.tool_calls:
            log.info(
                "step %d: %s %.50s", step, call.function.name, call.function.arguments
            )
            result = execute_tool(dispatch, call.function.name, call.function.arguments)
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": result}
            )
    raise StepLimitExceeded(f"No final answer after {max_steps} steps.")
