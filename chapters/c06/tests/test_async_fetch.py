import asyncio
from datetime import date
from pathlib import Path

import httpx
import pandas as pd
import pytest

from fake_openmeteo import make_transport
from pulse.async_fetch import fetch_all, make_client
from pulse.models import City

RAW = Path(__file__).parent.parent / "data" / "raw" / "openmeteo"
KTM = City("Kathmandu", "Bagmati", 27.7172, 85.3240, 1400)
NOWHERE = City("Nowhere", "-", 0.0, 0.0, 0)


def run(cities: list[City], **transport_kwargs: set[str]) -> pd.DataFrame:
    async def go() -> pd.DataFrame:
        transport = make_transport(RAW, latency=0, **transport_kwargs)
        async with make_client(transport=transport) as client:
            return await fetch_all(
                cities, date(2025, 1, 1), date(2025, 1, 1), client=client
            )

    return asyncio.run(go())  # plain sync test: no pytest plugin needed


def test_tidy_schema_after_a_retry() -> None:
    df = run([KTM], fail_once={"weather:27.7172"})
    assert len(df) == 24
    assert list(df.columns[:2]) == ["time", "city"]
    assert {"temperature_2m", "pm2_5", "pm10"} <= set(df.columns)


def test_client_errors_are_not_retried() -> None:
    with pytest.raises(ExceptionGroup) as info:
        run([KTM, NOWHERE])
    assert info.group_contains(httpx.HTTPStatusError)
