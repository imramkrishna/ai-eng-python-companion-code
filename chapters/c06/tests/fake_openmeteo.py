"""An offline Open-Meteo: httpx.MockTransport serving the sample JSON files."""

import asyncio
import json
from pathlib import Path

import httpx


def make_transport(
    raw_dir: Path, *, latency: float = 0.3, fail_once: set[str] | None = None
) -> httpx.MockTransport:
    payloads: dict[tuple[str, float, float], dict] = {}
    for path in raw_dir.glob("*_2025.json"):  # load once, not per request
        data = json.loads(path.read_text())
        kind = path.name.split("_")[0]  # "weather" or "air"
        payloads[(kind, data["latitude"], data["longitude"])] = data
    fail_once = set(fail_once or ())  # {"air:28.2096"}: 503 once for Pokhara air

    async def handler(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(latency)  # pretend the internet is slow
        params = request.url.params
        kind = "air" if request.url.host.startswith("air-quality") else "weather"
        key = (kind, float(params["latitude"]), float(params["longitude"]))
        if key not in payloads:
            return httpx.Response(404, json={"error": True, "reason": "no data"})
        if f"{kind}:{params['latitude']}" in fail_once:
            fail_once.discard(f"{kind}:{params['latitude']}")
            return httpx.Response(503, json={"error": True, "reason": "overloaded"})
        data = payloads[key]
        start, end = params["start_date"], params["end_date"]
        keep = [
            i for i, t in enumerate(data["hourly"]["time"]) if start <= t[:10] <= end
        ]
        hourly = {
            name: [values[i] for i in keep] for name, values in data["hourly"].items()
        }
        return httpx.Response(200, json={**data, "hourly": hourly})

    return httpx.MockTransport(handler)
