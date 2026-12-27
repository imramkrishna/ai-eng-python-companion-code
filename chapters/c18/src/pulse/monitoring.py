"""Structured logging, data checks and alerts for Pulse jobs."""

import logging
import uuid
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import httpx
import structlog
from sqlalchemy import Engine, text

KTM = ZoneInfo("Asia/Kathmandu")
log = structlog.get_logger()


def _human(_logger: object, _name: str, event: dict) -> str:
    """Compact console line: level [run_id] event key=value ..."""
    head = f"{event.pop('level'):<7} [{event.pop('run_id', '-')}] {event.pop('event')}"
    return " ".join([head, *(f"{k}={v}" for k, v in event.items())])


def configure_pipeline_logging(json: bool = True, level: int = logging.INFO) -> None:
    """JSON lines with UTC timestamps for machines; compact lines for terminals."""
    processors: list = [
        structlog.contextvars.merge_contextvars,  # adds run_id to every line
        structlog.processors.add_log_level,
        structlog.processors.format_exc_info,
    ]
    if json:
        processors += [
            structlog.processors.TimeStamper(fmt="iso", utc=True, key="ts"),
            structlog.processors.JSONRenderer(),
        ]
    else:
        processors.append(_human)
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(level),
    )


def new_run_id() -> str:
    return uuid.uuid4().hex[:8]


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


def check_freshness(engine: Engine, now: datetime, max_age: timedelta) -> Check:
    with engine.connect() as conn:
        latest = conn.execute(text("SELECT max(date) FROM daily_city_stats")).scalar()
    if latest is None:
        return Check("freshness", False, "daily_city_stats is empty")
    # A day is complete at the local midnight that ends it.
    complete_at = datetime.combine(latest + timedelta(days=1), time(), tzinfo=KTM)
    hours = (now - complete_at).total_seconds() / 3600
    ok = now - complete_at <= max_age
    return Check("freshness", ok, f"latest={latest} age={hours:.1f}h")


def check_null_rates(engine: Engine, run_date: date, max_rate: float = 0.2) -> Check:
    sql = text(
        "SELECT city, avg((pm2_5 IS NULL)::int) FROM readings "
        "WHERE time::date = :d GROUP BY city"
    )
    with engine.connect() as conn:
        rates = dict(conn.execute(sql, {"d": run_date}).all())
    bad = {city: f"{rate:.0%}" for city, rate in rates.items() if rate > max_rate}
    detail = f"pm2_5 nulls: {bad}" if bad else f"{len(rates)} cities ok"
    return Check("null_rate", bool(rates) and not bad, detail)


def check_recent_runs(engine: Engine, max_failures: int = 2) -> Check:
    sql = text("SELECT status FROM pipeline_runs ORDER BY started_at DESC LIMIT :n")
    with engine.connect() as conn:
        statuses = conn.scalars(sql, {"n": max_failures}).all()
    failing = len(statuses) == max_failures and set(statuses) == {"failed"}
    return Check("recent_runs", not failing, f"last {len(statuses)}: {statuses}")


def run_checks(engine: Engine, run_date: date, now: datetime) -> list[Check]:
    return [
        check_freshness(engine, now, max_age=timedelta(hours=30)),
        check_null_rates(engine, run_date),
        check_recent_runs(engine),
    ]


def format_alert(checks: list[Check], run_id: str) -> str:
    lines = [f":rotating_light: Pulse pipeline alert (run {run_id})"]
    return "\n".join(lines + [f"- *{c.name}*: {c.detail}" for c in checks if not c.ok])


def send_slack(webhook_url: str, message: str, client: httpx.Client) -> None:
    """Post to a Slack incoming webhook; alerting never crashes the job."""
    try:
        client.post(webhook_url, json={"text": message}, timeout=10).raise_for_status()
    except httpx.HTTPStatusError as exc:
        log.error("alert.failed", channel="slack", status=exc.response.status_code)
    except httpx.HTTPError as exc:  # DNS, TLS, timeout...
        log.error("alert.failed", channel="slack", error=type(exc).__name__)
    else:
        log.info("alert.sent", channel="slack")
