from datetime import date
from pathlib import Path

import httpx
import pytest
from fake_openmeteo import FakeOpenMeteo

from pulse.errors import SourceError
from pulse.http_client import make_client
from pulse.sources import TIDY_COLUMNS, OpenMeteoAPISource

RAW = Path(__file__).parents[1] / "data" / "raw" / "openmeteo"
DAY = date(2025, 1, 9)


def source_for(fake: FakeOpenMeteo, **kwargs) -> OpenMeteoAPISource:
    client = make_client(transport=httpx.MockTransport(fake), min_interval=0, **kwargs)
    return OpenMeteoAPISource(client)


def test_fetch_returns_tidy_frame() -> None:
    df = source_for(FakeOpenMeteo(RAW)).fetch("Kathmandu", DAY, DAY)
    assert list(df.columns) == TIDY_COLUMNS
    assert len(df) == 24 and df["time"].is_monotonic_increasing


def test_sends_local_timezone_and_dates() -> None:
    fake = FakeOpenMeteo(RAW)
    source_for(fake).fetch("Dharan", DAY, DAY)
    params = fake.requests[0].url.params
    assert params["timezone"] == "Asia/Kathmandu"
    assert params["start_date"] == params["end_date"] == "2025-01-09"


def test_retries_transient_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("time.sleep", lambda s: None)  # keep the test fast
    fake = FakeOpenMeteo(RAW, failures=[httpx.Response(502), httpx.Response(503)])
    df = source_for(fake).fetch("Pokhara", DAY, DAY)
    assert len(df) == 24 and len(fake.requests) == 4  # 2 failures + 2 endpoints


def test_client_errors_are_not_retried() -> None:
    fake = FakeOpenMeteo(RAW)
    with pytest.raises(SourceError, match="out of allowed range"):
        source_for(fake).fetch("Pokhara", date(2024, 1, 1), date(2024, 1, 2))
    assert len(fake.requests) == 1


def test_cache_serves_repeat_requests(tmp_path: Path) -> None:
    fake = FakeOpenMeteo(RAW)
    for _ in range(3):
        source_for(fake, cache_dir=tmp_path).fetch("Bharatpur", DAY, DAY)
    assert len(fake.requests) == 2
