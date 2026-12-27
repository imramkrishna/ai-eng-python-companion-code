"""A fake Open-Meteo API that serves the sample JSON files via httpx.MockTransport."""

import json
from datetime import date
from pathlib import Path

import httpx


class FakeOpenMeteo:
    """Callable handler for httpx.MockTransport; records every request it sees."""

    def __init__(self, raw_dir: Path, failures: list[httpx.Response] | None = None):
        self.raw_dir = raw_dir
        self.failures = list(failures or [])  # served first, one per request
        self.requests: list[httpx.Request] = []
        self._cache: dict[Path, dict] = {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.failures:
            return self.failures.pop(0)
        p = request.url.params
        kind = "air" if request.url.host.startswith("air-quality") else "weather"
        try:
            lat, lon = float(p["latitude"]), float(p["longitude"])
            start = date.fromisoformat(p["start_date"])
            end = date.fromisoformat(p["end_date"])
        except (KeyError, ValueError) as exc:
            return _error(f"Invalid or missing parameter: {exc}")
        if start.year != 2025 or end.year != 2025:
            return _error("Parameter 'start_date' is out of allowed range "
                          "from 2025-01-01 to 2025-12-31")
        payload = self._find(kind, lat, lon)
        if payload is None:
            return _error("No sample data for this location")
        wanted = p["hourly"].split(",")
        unknown = [v for v in wanted if v not in payload["hourly"]]
        if unknown:
            return _error(f"Cannot initialize variable from invalid value {unknown[0]}")
        rows = [i for i, t in enumerate(payload["hourly"]["time"])
                if start.isoformat() <= t[:10] <= end.isoformat()]
        hourly = {v: [payload["hourly"][v][i] for i in rows] for v in ["time", *wanted]}
        body = {k: payload[k] for k in ("latitude", "longitude", "timezone", "elevation")}
        return httpx.Response(200, json=body | {"hourly": hourly})

    def _find(self, kind: str, lat: float, lon: float) -> dict | None:
        for path in sorted(self.raw_dir.glob(f"{kind}_*_2025.json")):
            if path not in self._cache:
                self._cache[path] = json.loads(path.read_text(encoding="utf-8"))
            data = self._cache[path]
            if abs(data["latitude"] - lat) + abs(data["longitude"] - lon) < 0.01:
                return data
        return None


def _error(reason: str) -> httpx.Response:
    return httpx.Response(400, json={"error": True, "reason": reason})
