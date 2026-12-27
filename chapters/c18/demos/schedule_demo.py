"""The schedule library: an in-process loop, demonstrated with short intervals."""

import functools
import time
from collections.abc import Callable

import schedule

START = time.monotonic()


def say(text: str) -> None:
    print(f"t+{time.monotonic() - START:4.1f}s {text}")


def catch_exceptions(job: Callable[[], None]) -> Callable[[], None]:
    """Without this, an exception escapes run_pending() and ends the loop."""

    @functools.wraps(job)
    def wrapper() -> None:
        try:
            job()
        except Exception as exc:
            say(f"{job.__name__} failed: {exc!r}; loop keeps going")

    return wrapper


calls = 0


@catch_exceptions
def refresh() -> None:
    global calls
    calls += 1
    if calls == 2:
        raise ConnectionError("upstream timed out")
    say(f"refresh #{calls}, sleeping 1.5s")
    time.sleep(1.5)  # a slow job blocks every other job in the loop


schedule.every(2).seconds.do(say, "heartbeat")
schedule.every(3).seconds.do(refresh)

while time.monotonic() - START < 9.5:
    schedule.run_pending()
    idle = schedule.idle_seconds() or 1.0  # negative when a job is overdue
    time.sleep(min(max(idle, 0), 1))
