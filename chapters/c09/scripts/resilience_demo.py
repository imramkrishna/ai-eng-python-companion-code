import logging
import random
import shutil
import sys
import time
from datetime import date
from pathlib import Path

import httpx

sys.path.insert(0, "tests")
from fake_openmeteo import FakeOpenMeteo  # noqa: E402

from pulse.http_client import make_client
from pulse.sources import OpenMeteoAPISource

logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
random.seed(9)  # reproducible jitter for the book
shutil.rmtree(".cache/http", ignore_errors=True)

fake = FakeOpenMeteo(
    Path("data/raw/openmeteo"),
    failures=[
        httpx.Response(503),
        httpx.Response(429, headers={"Retry-After": "1"}),
    ],
)
day = date(2025, 3, 28)
for run in (1, 2):
    client = make_client(transport=httpx.MockTransport(fake), cache_dir=Path(".cache/http"))
    t0 = time.perf_counter()
    with client:
        df = OpenMeteoAPISource(client).fetch("Kathmandu", day, day)
    elapsed = time.perf_counter() - t0
    print(f"run {run}: {len(df)} rows in {elapsed:.2f}s, "
          f"fake API has seen {len(fake.requests)} requests")
print(sorted(p.name for p in Path(".cache/http").iterdir()))
