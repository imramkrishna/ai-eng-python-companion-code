"""APScheduler 3.x: overlapping runs, misfires and coalescing."""

import logging
import time
from datetime import datetime

from apscheduler.events import EVENT_JOB_EXECUTED as DONE
from apscheduler.events import EVENT_JOB_MAX_INSTANCES as BUSY
from apscheduler.events import EVENT_JOB_MISSED as MISSED
from apscheduler.events import JobEvent
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.background import BackgroundScheduler

logging.getLogger("apscheduler").setLevel(logging.CRITICAL)  # we report via events
NAMES = {DONE: "executed", MISSED: "missed", BUSY: "skipped (max_instances)"}
STORE = "postgresql+psycopg://postgres:postgres@localhost:5432/c18"
start = time.monotonic()


def on_event(event: JobEvent) -> None:
    # Submission events (max_instances) carry a list of run times instead.
    due = getattr(event, "scheduled_run_time", None) or event.scheduled_run_times[0]
    late = (datetime.now(due.tzinfo) - due).total_seconds()
    elapsed = time.monotonic() - start
    print(
        f"t+{elapsed:3.1f}s {event.job_id:<8} {NAMES[event.code]} (due {late:.1f}s ago)"
    )


def scheduler(persistent: bool) -> BackgroundScheduler:
    stores = {"default": SQLAlchemyJobStore(url=STORE)} if persistent else {}
    s = BackgroundScheduler(jobstores=stores, timezone="Asia/Kathmandu")
    s.add_listener(on_event, DONE | MISSED | BUSY)
    return s


print("--- 1. overlap protection")
s = scheduler(persistent=False)
s.add_job(time.sleep, "interval", args=[2.5], seconds=1, id="slow", max_instances=1)
s.start()
time.sleep(3.2)
s.shutdown()  # waits for the running job to finish

print("--- 2. a Postgres job store survives a 5-second outage")
s = scheduler(persistent=True)
for job_id, coalesce, grace in [
    ("coalesce", True, 30),
    ("catchup", False, 30),
    ("strict", False, 2),
]:
    s.add_job(
        time.sleep,
        "interval",
        args=[0],
        seconds=1,
        id=job_id,
        replace_existing=True,
        coalesce=coalesce,
        misfire_grace_time=grace,
    )
start = time.monotonic()
s.start()
time.sleep(1.2)
s.shutdown()  # jobs and their next_run_time stay in Postgres
time.sleep(5)
print("    restarting")
s = scheduler(persistent=True)  # a fresh process would do exactly this
s.start()
time.sleep(0.5)
s.shutdown()
