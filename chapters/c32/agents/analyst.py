"""The Pulse analyst agent built with langchain.agents.create_agent."""

from __future__ import annotations

import logging
import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any, Literal

from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentState,
    HumanInTheLoopMiddleware,
    ModelCallLimitMiddleware,
    ToolCallLimitMiddleware,
    ToolCallRequest,
    before_model,
    wrap_tool_call,
)
from langchain.tools import ToolRuntime, tool
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import ToolMessage
from langgraph.runtime import Runtime
from langgraph.types import Command
from sqlalchemy import Engine
from sqlalchemy.exc import DBAPIError

from agents import sql_tools

log = logging.getLogger("pulse.agent")

SYSTEM_PROMPT = """You are Pulse Analyst, a careful data analyst for Pulse Labs.
Answer questions about air quality and weather in five Nepali cities by querying
the Postgres warehouse. Always describe a table before your first query on it.
Use daily_city_stats for daily questions and readings for hourly ones.
Never invent numbers: every figure in your answer must come from a query result.
If the data cannot answer the question, say so."""

ROW_LIMITS = {"viewer": 20, "analyst": 50}


@dataclass(frozen=True)
class AnalystContext:
    """Per-request facts the app knows and the model must not control."""

    user_id: str
    role: Literal["viewer", "analyst"] = "viewer"


@cache
def get_engine() -> Engine:
    return sql_tools.make_reader_engine()


@tool(parse_docstring=True)
def list_tables() -> str:
    """List the warehouse tables you are allowed to query."""
    return sql_tools.list_tables()


@tool(parse_docstring=True)
def describe_table(table: str) -> str:
    """Show the columns, types and three sample rows of a warehouse table.

    Args:
        table: Table name exactly as returned by list_tables.
    """
    return sql_tools.describe_table(get_engine(), table)


@tool(parse_docstring=True)
def run_sql(sql: str, runtime: ToolRuntime[AnalystContext]) -> str:
    """Run ONE read-only PostgreSQL SELECT query and return the rows as text.

    Results are capped (20-50 rows), so aggregate in SQL instead of fetching raw
    rows. Use ISO dates such as '2025-01-31'.

    Args:
        sql: A single SELECT statement. No semicolons, no DDL or DML.
    """
    ctx = runtime.context
    log.info("run_sql user=%s role=%s", ctx.user_id, ctx.role)
    return sql_tools.run_sql(get_engine(), sql, max_rows=ROW_LIMITS[ctx.role])


REPORTS_DIR = Path(os.environ.get("PULSE_REPORTS_DIR", "reports"))


@tool(parse_docstring=True)
def save_report(title: str, markdown: str, runtime: ToolRuntime[AnalystContext]) -> str:
    """Save a finished markdown report to the user's report folder.

    Args:
        title: Short report title, used for the file name.
        markdown: The full report body in markdown.
    """
    slug = "".join(c if c.isalnum() else "-" for c in title.lower()).strip("-")
    path = REPORTS_DIR / runtime.context.user_id / f"{slug[:60]}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {title}\n\n{markdown}\n", encoding="utf-8")
    return f"Saved {path}"


@before_model
def log_turn(
    state: AgentState, runtime: Runtime[AnalystContext]
) -> dict[str, Any] | None:
    """Record each model call; returning None leaves the state unchanged."""
    log.info(
        "model call: user=%s messages=%d",
        runtime.context.user_id,
        len(state["messages"]),
    )
    return None


@wrap_tool_call
def tool_guard(
    request: ToolCallRequest, handler: Callable[[ToolCallRequest], Any]
) -> ToolMessage | Command:
    """Time every tool call and turn expected failures into readable errors."""
    name = request.tool_call["name"]
    started = time.perf_counter()
    try:
        result = handler(request)
    except (sql_tools.UnsafeQueryError, DBAPIError) as exc:
        detail = exc.orig if isinstance(exc, DBAPIError) else exc
        result = ToolMessage(
            content=f"Error: {detail}",
            tool_call_id=request.tool_call["id"],
            name=name,
            status="error",
        )
    log.info("tool %s took %.0f ms", name, (time.perf_counter() - started) * 1000)
    return result


def build_agent(
    model: str | BaseChatModel | None = None,
    *,
    extra_middleware: list[Any] | None = None,
    **kwargs: Any,
):
    model = model or os.environ.get("PULSE_AGENT_MODEL", "openai:gpt-5.4-mini")
    middleware = [
        log_turn,
        tool_guard,
        ModelCallLimitMiddleware(run_limit=8, exit_behavior="end"),
        ToolCallLimitMiddleware(tool_name="run_sql", run_limit=5),
        HumanInTheLoopMiddleware(
            interrupt_on={
                "save_report": {"allowed_decisions": ["approve", "edit", "reject"]}
            }
        ),
        *(extra_middleware or []),
    ]
    return create_agent(
        model,
        tools=[list_tables, describe_table, run_sql, save_report],
        system_prompt=SYSTEM_PROMPT,
        middleware=middleware,
        context_schema=AnalystContext,
        **kwargs,
    )
