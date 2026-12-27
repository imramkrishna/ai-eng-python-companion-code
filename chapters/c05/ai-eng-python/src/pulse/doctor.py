"""Health checks for raw Open-Meteo files (the `pulse doctor` command)."""

import json
import logging
from dataclasses import dataclass
from pathlib import Path

from pulse.errors import PulseError, SourceError, ValidationError

logger = logging.getLogger(__name__)

REQUIRED_KEYS = ("latitude", "longitude", "timezone", "hourly")


@dataclass(frozen=True)
class FileReport:
    path: Path
    hours: int
    missing: dict[str, int]  # variable name -> count of null values


def inspect_raw_file(path: Path) -> FileReport:
    """Read one Open-Meteo JSON file and verify its shape."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SourceError("file not found", source=path.name) from exc
    except json.JSONDecodeError as exc:
        msg = f"invalid JSON at line {exc.lineno}"
        raise SourceError(msg, source=path.name) from exc

    absent = [key for key in REQUIRED_KEYS if key not in payload]
    if absent:
        raise ValidationError(f"{path.name}: missing keys {absent}", field=absent[0])

    hourly: dict[str, list[float | None]] = payload["hourly"]
    times = hourly.get("time", [])
    for name, values in hourly.items():
        if len(values) != len(times):
            raise ValidationError(
                f"{path.name}: {name} has {len(values)} of {len(times)} hours",
                field=name,
            )
    missing = {
        name: vals.count(None) for name, vals in hourly.items() if name != "time"
    }
    logger.debug("inspected %s", path.name, extra={"hours": len(times)})
    return FileReport(path=path, hours=len(times), missing=missing)


def check_city_files(
    raw_dir: Path, cities: list[str], year: int = 2025
) -> list[FileReport]:
    """Inspect every weather and air file, reporting all failures together."""
    reports: list[FileReport] = []
    errors: list[PulseError] = []
    for city in cities:
        for kind in ("weather", "air"):
            path = raw_dir / f"{kind}_{city}_{year}.json"
            try:
                reports.append(inspect_raw_file(path))
            except PulseError as exc:
                exc.add_note(f"while checking {kind} data for {city}")
                errors.append(exc)
    if errors:
        total = len(cities) * 2
        raise ExceptionGroup(f"{len(errors)} of {total} raw files failed", errors)
    return reports
