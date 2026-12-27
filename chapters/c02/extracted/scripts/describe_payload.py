import json
from pathlib import Path
from typing import Any

RAW_DIR = Path("data/raw/openmeteo")


def describe(payload: dict[str, Any]) -> str:
    """Summarize an Open-Meteo response, whatever shape it arrived in."""
    match payload:
        case {"error": True, "reason": str(reason)}:
            return f"API error: {reason}"
        case {"hourly": {"time": [first, *_] as times, **series}} if series:
            names = ", ".join(sorted(series))
            return f"{len(times):,} hours from {first} to {times[-1]}: {names}"
        case {"hourly": {"time": list()}}:
            return "no data: the hourly block has no hours or no series"
        case {"latitude": float(lat), "longitude": float(lon)}:
            return f"metadata only for ({lat:.2f}, {lon:.2f})"
        case _:
            return f"unrecognized payload with keys {sorted(payload)}"


real = json.loads((RAW_DIR / "air_kathmandu_2025.json").read_text())
samples = [
    real,
    {"error": True, "reason": "Parameter 'hourly' is invalid: pm25"},
    {"hourly": {"time": ["2025-01-01T00:00"]}},
    {"latitude": 26.8125, "longitude": 87.2836},
    {"status": "ok", "data": [1, 2, 3]},
]
for payload in samples:
    print(describe(payload))
