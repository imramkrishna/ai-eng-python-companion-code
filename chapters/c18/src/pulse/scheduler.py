"""Scheduled entry points for the Pulse pipeline: once, serve and health."""

import argparse
import sys
import time
from datetime import date, datetime, timedelta

import httpx
import structlog
from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_MISSED, JobEvent
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import Engine, create_engine, text

from pulse.config import get_settings
from pulse.etl import run_pipeline
from pulse.monitoring import (
    KTM,
    check_freshness,
    check_recent_runs,
    configure_pipeline_logging,
    format_alert,
    new_run_id,
    run_checks,
    send_slack,
)

DAILY_CRON = "15 6 * * *"  # 06:15 Kathmandu, when yesterday's data is final
LOCK_ID = 180_001  # any bigint unique to this job, shared by every host
EXIT_OK, EXIT_FAILED, EXIT_BUSY = 0, 1, 75
log = structlog.get_logger()


def notify(message: str) -> None:
    if (url := get_settings().slack_webhook_url) is None:
        log.warning("alert.unsent", reason="no webhook configured")
        return
    with httpx.Client() as client:
        send_slack(url, message, client)


def already_succeeded(engine: Engine, run_date: date) -> bool:
    """The idempotency key of a daily run is its run_date."""
    sql = text(
        "SELECT EXISTS (SELECT 1 FROM pipeline_runs "
        "WHERE run_date = :d AND status = 'success')"
    )
    with engine.connect() as conn:
        return bool(conn.execute(sql, {"d": run_date}).scalar())


def run_once(run_date: date | None = None, *, force: bool = False) -> int:
    """Run the daily pipeline at most once per date, on at most one host."""
    run_date = run_date or datetime.now(KTM).date() - timedelta(days=1)
    run_id = new_run_id()
    structlog.contextvars.bind_contextvars(run_id=run_id)
    engine = create_engine(get_settings().database_url)
    try:
        with engine.connect() as lock_conn:  # the lock lives as long as this session
            lock = {"id": LOCK_ID}
            if not lock_conn.scalar(text("SELECT pg_try_advisory_lock(:id)"), lock):
                log.warning("run.busy", reason="another host holds the lock")
                return EXIT_BUSY
            try:
                return _run_locked(engine, run_date, run_id, force)
            finally:
                lock_conn.execute(text("SELECT pg_advisory_unlock(:id)"), lock)
    finally:
        structlog.contextvars.clear_contextvars()
        engine.dispose()


def _run_locked(engine: Engine, run_date: date, run_id: str, force: bool) -> int:
    if not force and already_succeeded(engine, run_date):
        log.info("run.skipped", reason="already succeeded", run_date=str(run_date))
        return EXIT_OK
    log.info("run.started", run_date=str(run_date))
    started = time.perf_counter()
    try:
        result = run_pipeline(run_date)
    except Exception as exc:
        log.exception("run.failed")
        notify(f"Pulse run {run_id} for {run_date} failed: {exc!r}")
        return EXIT_FAILED
    seconds = round(time.perf_counter() - started, 2)
    log.info("run.finished", rows=result["rows_loaded"], duration_s=seconds)
    failing = [c for c in run_checks(engine, run_date, datetime.now(KTM)) if not c.ok]
    for check in failing:
        log.warning("check.failed", check=check.name, detail=check.detail)
    if failing:
        notify(format_alert(failing, run_id))
    return EXIT_OK


def health() -> int:
    """Exit 0 only if data is fresh and runs are not failing (for probes)."""
    engine = create_engine(get_settings().database_url)
    checks = [
        check_freshness(engine, datetime.now(KTM), timedelta(hours=30)),
        check_recent_runs(engine),
    ]
    for c in checks:
        print(f"{'OK ' if c.ok else 'BAD'} {c.name:<12} {c.detail}")
    return EXIT_OK if all(c.ok for c in checks) else EXIT_FAILED


def serve_apscheduler(cron: str = DAILY_CRON) -> None:
    scheduler = BlockingScheduler(
        timezone=KTM,
        job_defaults={"coalesce": True, "max_instances": 1, "misfire_grace_time": 3600},
    )
    trigger = CronTrigger.from_crontab(cron, timezone=KTM)
    scheduler.add_job(run_once, trigger, id="pulse-daily")  # run_once never raises

    def on_problem(event: JobEvent) -> None:
        log.error("scheduler.problem", job_id=event.job_id, code=event.code)

    scheduler.add_listener(on_problem, EVENT_JOB_ERROR | EVENT_JOB_MISSED)
    log.info("scheduler.started", cron=cron)
    scheduler.start()  # blocks until Ctrl+C or SIGTERM


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pulse-scheduler")
    parser.add_argument("--json-logs", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)
    once = sub.add_parser("once")
    once.add_argument("--date", type=date.fromisoformat)
    once.add_argument("--force", action="store_true")  # ignore idempotency key
    serve = sub.add_parser("serve")
    serve.add_argument("--cron", default=DAILY_CRON)
    sub.add_parser("health")
    args = parser.parse_args(argv)

    configure_pipeline_logging(json=args.json_logs)
    if args.command == "once":
        return run_once(args.date, force=args.force)
    if args.command == "health":
        return health()
    serve_apscheduler(args.cron)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
