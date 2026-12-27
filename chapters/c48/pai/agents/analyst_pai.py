"""The Pulse analyst agent, rebuilt with PydanticAI."""

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field
from pydantic_ai import (
    Agent,
    DeferredToolRequests,
    ModelRetry,
    RunContext,
    ToolReturnPart,
    UsageLimits,
)
from sqlalchemy import Engine

from agents import sql_tools

TableName = Literal["cities", "daily_city_stats", "readings"]
ROW_LIMITS = {"viewer": 20, "analyst": 50}
LIMITS = UsageLimits(request_limit=8, tool_calls_limit=8)
REPORTS_DIR = Path(os.environ.get("PULSE_REPORTS_DIR", "reports"))
MODEL = os.environ.get("ATLAS_MODEL", "openai:gpt-5.4-mini")


@dataclass(frozen=True)
class AnalystDeps:
    """Per-request facts and resources; the model never sees or sets these."""

    user_id: str
    engine: Engine
    role: Literal["viewer", "analyst"] = "viewer"


class AnalystAnswer(BaseModel):
    answer: str = Field(description="Plain-language answer with the key figures")
    queries: list[str] = Field(description="Every SQL query the answer relies on")


analyst = Agent(
    MODEL,
    deps_type=AnalystDeps,
    output_type=[AnalystAnswer, DeferredToolRequests],
    instructions=(
        "You are Pulse Analyst, a careful data analyst for Pulse Labs. Answer "
        "questions about air quality and weather in five Nepali cities by querying "
        "the Postgres warehouse. Describe a table before your first query on it. "
        "Use daily_city_stats for daily questions and readings for hourly ones. "
        "Every figure in your answer must come from a query result."
    ),
    retries=2,  # ModelRetry budget per tool and for output validation
    defer_model_check=True,  # build without an API key; tests swap the model
)


@analyst.tool_plain
def list_tables() -> str:
    """List the warehouse tables you are allowed to query."""
    return sql_tools.list_tables()


@analyst.tool
def describe_table(ctx: RunContext[AnalystDeps], table: TableName) -> str:
    """Show the columns, types and three sample rows of a warehouse table.

    Args:
        table: The table to describe.
    """
    return sql_tools.describe_table(ctx.deps.engine, table)


@analyst.tool(retries=3)
def run_sql(ctx: RunContext[AnalystDeps], sql: str) -> str:
    """Run ONE read-only PostgreSQL SELECT and return the rows as text.

    Results are capped, so aggregate in SQL. Use ISO dates such as '2025-01-31'.

    Args:
        sql: A single SELECT statement. No semicolons, no DDL or DML.
    """
    try:
        return sql_tools.run_sql(ctx.deps.engine, sql, ROW_LIMITS[ctx.deps.role])
    except sql_tools.UnsafeQueryError as exc:
        raise ModelRetry(f"Query rejected: {exc}") from exc


@analyst.tool(requires_approval=True)
def save_report(ctx: RunContext[AnalystDeps], title: str, markdown: str) -> str:
    """Save a finished markdown report to the user's report folder.

    Args:
        title: Short report title, used for the file name.
        markdown: The full report body in markdown.
    """
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    path = REPORTS_DIR / ctx.deps.user_id / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {title}\n\n{markdown}\n", encoding="utf-8")
    return f"Saved {path}"


NUMBER = re.compile(r"\d+\.\d+|\d{2,}")
NOT_FIGURES = re.compile(r"PM2\.5|PM10|\b(?:19|20)\d{2}\b")  # labels and years


@analyst.output_validator
def figures_come_from_queries(
    ctx: RunContext[AnalystDeps], output: AnalystAnswer | DeferredToolRequests
) -> AnalystAnswer | DeferredToolRequests:
    """Reject answers that quote numbers no tool ever returned."""
    if isinstance(output, DeferredToolRequests):
        return output
    seen = " ".join(
        str(part.content)
        for message in ctx.messages
        for part in message.parts
        if isinstance(part, ToolReturnPart)
        and part.tool_name == "run_sql"
        and part.outcome == "success"  # not rejections or our own retry notes
    )
    figures = NUMBER.findall(NOT_FIGURES.sub("", output.answer))
    invented = [n for n in figures if n not in seen]
    if invented:
        raise ModelRetry(f"These figures are not in any query result: {invented}")
    return output
