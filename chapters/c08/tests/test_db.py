import os

import pandas as pd
import pytest
from sqlalchemy import func, select

from pulse.db import (
    MEASURES,
    make_engine,
    metadata,
    readings,
    upsert_cities,
    upsert_readings,
)

URL = os.environ.get("PULSE_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(URL is None, reason="needs a scratch Postgres DB")

DHARAN = {
    "name": "Dharan",
    "province": "Koshi",
    "district": "Sunsari",
    "latitude": 26.81,
    "longitude": 87.28,
    "elevation_m": 349,
}


@pytest.fixture
def engine():
    engine = make_engine(URL)
    metadata.drop_all(engine)  # the test database is disposable by design
    metadata.create_all(engine)
    yield engine
    metadata.drop_all(engine)
    engine.dispose()


def test_upsert_is_idempotent_and_applies_corrections(engine):
    times = pd.date_range("2025-01-01", periods=24, freq="h")
    df = pd.DataFrame({"city": "Dharan", "time": times, "pm2_5": 40.0})
    df = df.reindex(columns=["city", "time", *MEASURES])  # other measures: NaN
    df.loc[23, "pm2_5"] = None

    assert upsert_cities(engine, pd.DataFrame([DHARAN])) == 1
    assert upsert_readings(engine, df) == 24
    assert upsert_readings(engine, df) == 0  # same data again: nothing written

    df.loc[0, "pm2_5"] = 41.5  # a late correction
    assert upsert_readings(engine, df) == 1
    with engine.connect() as conn:
        missing = select(func.count()).where(readings.c.pm2_5.is_(None))
        assert conn.scalar(missing) == 1  # NaN arrived as SQL NULL
