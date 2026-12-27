import json
from pathlib import Path

import pytest

from pulse.doctor import check_city_files, inspect_raw_file
from pulse.errors import PulseError, SourceError, ValidationError


def write_json(path: Path, hourly: dict[str, list]) -> Path:
    payload = {"latitude": 27.7, "longitude": 85.3, "timezone": "Asia/Kathmandu"}
    path.write_text(json.dumps(payload | {"hourly": hourly}), encoding="utf-8")
    return path


def test_counts_hours_and_nulls(tmp_path: Path) -> None:
    hourly = {"time": ["t0", "t1", "t2"], "pm2_5": [12.0, None, 30.5]}
    report = inspect_raw_file(write_json(tmp_path / "air.json", hourly))
    assert report.hours == 3
    assert report.missing == {"pm2_5": 1}


def test_missing_file_is_a_source_error(tmp_path: Path) -> None:
    with pytest.raises(SourceError, match="file not found") as info:
        inspect_raw_file(tmp_path / "nope.json")
    assert isinstance(info.value.__cause__, FileNotFoundError)
    assert isinstance(info.value, PulseError)


def test_ragged_columns_name_the_field(tmp_path: Path) -> None:
    hourly = {"time": ["t0", "t1"], "pm10": [40.0]}
    with pytest.raises(ValidationError) as info:
        inspect_raw_file(write_json(tmp_path / "air.json", hourly))
    assert info.value.field == "pm10"


def test_all_failures_are_reported_together(tmp_path: Path) -> None:
    with pytest.RaisesGroup(SourceError, SourceError):
        check_city_files(tmp_path, ["dharan"])
