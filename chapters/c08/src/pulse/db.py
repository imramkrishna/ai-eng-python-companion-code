"""The Pulse warehouse schema and loaders (SQLAlchemy 2.x Core)."""

from __future__ import annotations

from collections.abc import Iterator

import pandas as pd
from sqlalchemy import (
    Column,
    DateTime,
    Engine,
    Float,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    func,
    or_,
)
from sqlalchemy.dialects.postgresql import insert as pg_insert

metadata = MetaData()

cities = Table(
    "cities",
    metadata,
    Column("name", String(50), primary_key=True),
    Column("province", String(50), nullable=False),
    Column("district", String(50), nullable=False),
    Column("latitude", Float, nullable=False),
    Column("longitude", Float, nullable=False),
    Column("elevation_m", Integer, nullable=False),
)

MEASURES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "pm2_5",
    "pm10",
]

readings = Table(
    "readings",
    metadata,
    Column("city", ForeignKey("cities.name"), primary_key=True),
    Column("time", DateTime, primary_key=True),  # naive local time (Asia/Kathmandu)
    *(Column(name, Float) for name in MEASURES),  # NULL means "sensor had no value"
    Column("updated_at", DateTime(timezone=True), server_default=func.now()),
    Index("ix_readings_time", "time"),  # cross-city time-range queries
)


def make_engine(url: str, *, echo: bool = False) -> Engine:
    """Create the process-wide Engine (one per database URL, reused everywhere)."""
    return create_engine(url, echo=echo, pool_pre_ping=True)


def to_records(df: pd.DataFrame) -> list[dict]:
    """DataFrame -> list of dicts with NaN/NaT turned into None (SQL NULL)."""
    return df.astype(object).where(df.notna(), None).to_dict("records")


def _batches(rows: list[dict], size: int) -> Iterator[list[dict]]:
    for start in range(0, len(rows), size):
        yield rows[start : start + size]


def upsert(
    engine: Engine, table: Table, df: pd.DataFrame, *, batch_size: int = 5_000
) -> int:
    """INSERT ... ON CONFLICT DO UPDATE keyed on the table's primary key.

    Returns how many rows were inserted or changed. Rows identical to what is
    already stored are skipped, so re-running a load writes nothing.
    """
    keys = [col.name for col in table.primary_key]
    values = [name for name in df.columns if name in table.c and name not in keys]
    stmt = pg_insert(table)
    excluded = stmt.excluded  # the row that was proposed for insertion
    changes = {name: excluded[name] for name in values}
    if "updated_at" in table.c:
        changes["updated_at"] = func.now()
    stmt = stmt.on_conflict_do_update(
        index_elements=keys,
        set_=changes,
        where=or_(*(table.c[name].is_distinct_from(excluded[name]) for name in values)),
    ).returning(*table.primary_key)  # one row back per inserted or updated row
    written = 0
    with engine.begin() as conn:  # one transaction: every batch lands, or none
        for batch in _batches(to_records(df[keys + values]), batch_size):
            written += len(conn.execute(stmt, batch).all())
    return written


def upsert_cities(engine: Engine, df: pd.DataFrame) -> int:
    return upsert(engine, cities, df)


def upsert_readings(engine: Engine, df: pd.DataFrame) -> int:
    return upsert(engine, readings, df[["city", "time", *MEASURES]])
