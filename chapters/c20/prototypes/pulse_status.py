"""Pulse status API, version 0: plain ASGI, no framework (rewritten in Ch 24)."""

import json
import logging
import os
import re
from pathlib import Path

import pandas as pd

from pulse.aqi import pm25_category

log = logging.getLogger("uvicorn.error")  # share uvicorn's log output
DATA = Path(os.environ.get("PULSE_CSV", "data/pulse_hourly_2025.csv"))
LATEST: dict[str, dict] = {}  # filled once at startup, read on every request
CITY_ROUTE = re.compile(r"^/v0/cities/(?P<city>[a-z]+)/latest$")


def load_latest(path: Path) -> dict[str, dict]:
    df = pd.read_csv(path, parse_dates=["time"]).dropna(subset=["pm2_5"])
    last = df.sort_values("time").groupby("city").tail(1)
    return {
        row.city.lower(): {
            "city": row.city,
            "time": row.time.isoformat(),
            "temperature_2m": row.temperature_2m,
            "pm2_5": row.pm2_5,
            "category": pm25_category(row.pm2_5),
        }
        for row in last.itertuples()
    }


async def respond(send, status: int, data: object, headers=()) -> None:
    body = json.dumps(data).encode()
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode()),
                *headers,
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})


async def lifespan(receive, send) -> None:
    await receive()  # {"type": "lifespan.startup"}
    try:
        LATEST.update(load_latest(DATA))
    except (OSError, ValueError) as exc:  # bad path or bad CSV: refuse to start
        await send({"type": "lifespan.startup.failed", "message": str(exc)})
        return
    log.info("Loaded latest readings for %d cities", len(LATEST))
    await send({"type": "lifespan.startup.complete"})
    await receive()  # {"type": "lifespan.shutdown"}
    await send({"type": "lifespan.shutdown.complete"})


async def app(scope: dict, receive, send) -> None:
    if scope["type"] == "lifespan":
        return await lifespan(receive, send)
    path, method = scope["path"], scope["method"]
    if method != "GET":
        return await respond(
            send, 405, {"error": "method not allowed"}, [(b"allow", b"GET")]
        )
    if path == "/v0/cities":
        return await respond(send, 200, sorted(LATEST))
    if match := CITY_ROUTE.match(path):
        city = match["city"]
        if city in LATEST:
            return await respond(send, 200, LATEST[city])
        return await respond(send, 404, {"error": f"unknown city {city!r}"})
    await respond(send, 404, {"error": "not found"})
