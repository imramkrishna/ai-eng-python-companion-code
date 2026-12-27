"""Read-only SQL tools for the Pulse analyst agent (framework-free)."""

from __future__ import annotations

import os

import sqlglot
from sqlalchemy import Engine, create_engine, inspect, text
from sqlglot import exp

ALLOWED_TABLES = frozenset({"cities", "readings", "daily_city_stats"})
BLOCKED_FUNCTIONS = frozenset({"set_config", "dblink", "lo_import", "lo_export"})
MAX_ROWS = 50
STATEMENT_TIMEOUT_MS = 3_000
MAX_RESULT_CHARS = 4_000


class UnsafeQueryError(ValueError):
    """The SQL failed validation; the message is safe to show the model."""


def make_reader_engine(url: str | None = None) -> Engine:
    """Engine that logs in as the SELECT-only `pulse_reader` role."""
    url = url or os.environ.get(
        "PULSE_READER_URL",
        "postgresql+psycopg://pulse_reader:reader@localhost:5432/c48",
    )
    return create_engine(url, pool_pre_ping=True)


def list_tables() -> str:
    """Names of the tables the agent may query, one per line."""
    return "\n".join(sorted(ALLOWED_TABLES))


def describe_table(engine: Engine, table: str) -> str:
    """Columns and types of one allowed table, plus three sample rows."""
    if table not in ALLOWED_TABLES:
        raise UnsafeQueryError(
            f"Unknown table {table!r}. Available: {', '.join(sorted(ALLOWED_TABLES))}"
        )
    columns = inspect(engine).get_columns(table)
    lines = [f"{c['name']} {c['type']}" for c in columns]
    sample = run_sql(engine, f"SELECT * FROM {table}", max_rows=3)
    return f"TABLE {table}\n" + "\n".join(lines) + f"\n\nSample rows:\n{sample}"


def validate_sql(sql: str, max_rows: int = MAX_ROWS) -> str:
    """Return a safe, LIMITed version of `sql` or raise UnsafeQueryError."""
    try:
        statements = sqlglot.parse(sql, read="postgres")
    except sqlglot.errors.ParseError as exc:
        first = exc.errors[0] if exc.errors else {"description": "syntax error"}
        raise UnsafeQueryError(
            f"Could not parse SQL: {first['description']} near "
            f"{first.get('highlight', '?')!r}"
        ) from exc
    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise UnsafeQueryError("Send exactly one SQL statement.")
    tree = statements[0]
    if not isinstance(tree, exp.Query):
        raise UnsafeQueryError("Only SELECT queries are allowed.")
    writes = (exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop)
    if any(tree.find_all(*writes)):
        raise UnsafeQueryError("Data-modifying statements are not allowed.")

    cte_names = {cte.alias_or_name for cte in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        allowed = table.name in ALLOWED_TABLES | cte_names
        if not allowed or table.db not in ("", "public"):
            raise UnsafeQueryError(
                f"Table {table.sql()!r} is not available. "
                f"Use one of: {', '.join(sorted(ALLOWED_TABLES))}"
            )
    for func in tree.find_all(exp.Func):
        name = func.name if isinstance(func, exp.Anonymous) else func.sql_name()
        name = name.lower()
        if name in BLOCKED_FUNCTIONS or name.startswith("pg_"):
            raise UnsafeQueryError(f"Function {name!r} is not allowed.")

    limit = tree.args.get("limit")
    current = None
    if limit is not None and isinstance(limit.expression, exp.Literal):
        current = int(limit.expression.name)
    if current is None or current > max_rows:
        tree = tree.limit(max_rows)
    return tree.sql(dialect="postgres")


def run_sql(engine: Engine, sql: str, max_rows: int = MAX_ROWS) -> str:
    """Validate and run a query in a read-only, time-limited transaction."""
    safe_sql = validate_sql(sql, max_rows=max_rows)
    with engine.connect() as conn, conn.begin():
        conn.execute(text("SET TRANSACTION READ ONLY"))
        conn.execute(text(f"SET LOCAL statement_timeout = {STATEMENT_TIMEOUT_MS}"))
        result = conn.execute(text(safe_sql))
        header = list(result.keys())
        rows = result.fetchall()
    lines = [" | ".join(header)]
    lines += [" | ".join("" if v is None else str(v) for v in row) for row in rows]
    out = "\n".join(lines)
    if len(out) > MAX_RESULT_CHARS:
        out = out[:MAX_RESULT_CHARS] + "\n... (truncated)"
    return f"{out}\n({len(rows)} rows)"
