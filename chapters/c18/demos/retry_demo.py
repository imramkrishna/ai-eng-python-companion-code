"""Exercise retries and the circuit breaker with a fake source."""

from collections import Counter
from datetime import date

import httpx
import pandas as pd
import structlog

from pulse.config import get_settings
from pulse.monitoring import configure_pipeline_logging, new_run_id
from pulse.reliability import CircuitBreaker, fetch_cities


class FlakySource:
    """Fails a scripted number of times per city, then returns real sample rows."""

    def __init__(self, df: pd.DataFrame, plan: dict[str, Exception | int]) -> None:
        self.df, self.plan, self.calls = df, plan, Counter()

    def fetch(self, city: str, start: date, end: date) -> pd.DataFrame:
        self.calls[city] += 1
        failure = self.plan.get(city, 0)
        if isinstance(failure, Exception):
            raise failure  # permanent: retrying will not help
        if self.calls[city] <= failure:
            raise httpx.ConnectError("connection reset")
        rows = self.df[
            (self.df.city.str.lower() == city) & (self.df.time.dt.date == start)
        ]
        return rows.reset_index(drop=True)


configure_pipeline_logging(json=False)
run_id = new_run_id()
structlog.contextvars.bind_contextvars(run_id=run_id)
df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
cities, day = get_settings().cities, date(2025, 3, 14)

print("--- run 1: one flaky city, one broken city")
source = FlakySource(df, {"pokhara": 2, "biratnagar": KeyError("pm2_5")})
result = fetch_cities(source, cities, day, day, base_delay=0.2)
print("loaded:", list(result.frames))
print("failed:", result.failed)

print("--- run 2: the API is down for everyone")
down = FlakySource(df, {city: 99 for city in cities})
breaker = CircuitBreaker(failure_threshold=2)
result = fetch_cities(down, cities, day, day, breaker, attempts=2, base_delay=0.1)
print("calls:", dict(down.calls))
