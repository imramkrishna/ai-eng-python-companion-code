import pandas as pd
from sqlalchemy import (Column, DateTime, Engine, Float, MetaData, String, Table,
                        create_engine)
from sqlalchemy.dialects.postgresql import insert

metadata = MetaData()

cities = Table("cities", metadata, Column("name", String(40), primary_key=True),
               Column("province", String(40)), Column("latitude", Float),
               Column("longitude", Float), Column("elevation_m", Float))

readings = Table(
    "readings", metadata,
    Column("city", String(40), primary_key=True),
    Column("time", DateTime, primary_key=True),
    Column("temperature_2m", Float), Column("relative_humidity_2m", Float),
    Column("precipitation", Float), Column("wind_speed_10m", Float),
    Column("pm2_5", Float), Column("pm10", Float),
)


def make_engine(url: str) -> Engine:
    return create_engine(url, pool_pre_ping=True)


def upsert_readings(engine: Engine, df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    records = df.astype(object).where(df.notna(), None).to_dict("records")
    stmt = insert(readings)
    cols = [c.name for c in readings.columns if not c.primary_key]
    stmt = stmt.on_conflict_do_update(index_elements=["city", "time"],
                                      set_={c: stmt.excluded[c] for c in cols})
    with engine.begin() as conn:
        conn.execute(stmt, records)
    return len(records)


# --- Chapter 17: warehouse tables for the ETL pipeline --------------------------
from sqlalchemy import Date, Index, Integer, Text  # noqa: E402

daily_city_stats = Table(
    "daily_city_stats",
    metadata,
    Column("city", String(40), primary_key=True),
    Column("date", Date, primary_key=True),
    Column("temp_mean", Float),
    Column("temp_min", Float),
    Column("temp_max", Float),
    Column("rain_mm", Float),
    Column("pm25_mean", Float),
    Column("pm25_max", Float),
    Column("aqi_category", String(40)),
)

pipeline_runs = Table(
    "pipeline_runs",
    metadata,
    Column("run_id", String(32), primary_key=True),
    Column("pipeline", String(40), nullable=False),
    Column("run_date", Date, nullable=False),
    Column("status", String(10), nullable=False),  # running | success | failed
    Column("started_at", DateTime(timezone=True), nullable=False),
    Column("finished_at", DateTime(timezone=True)),
    Column("duration_s", Float),
    Column("rows_extracted", Integer),
    Column("rows_rejected", Integer),
    Column("rows_loaded", Integer),
    Column("daily_rows", Integer),
    Column("error", Text),
    Index("ix_pipeline_runs_date", "pipeline", "run_date"),
)


def upsert_df(engine: Engine, table: Table, df: pd.DataFrame, keys: list[str]) -> int:
    """Insert rows, updating non-key columns when the key already exists."""
    if df.empty:
        return 0
    records = df.astype(object).where(df.notna(), None).to_dict("records")
    stmt = insert(table)
    update_cols = {c: stmt.excluded[c] for c in df.columns if c not in keys}
    stmt = stmt.on_conflict_do_update(index_elements=keys, set_=update_cols)
    with engine.begin() as conn:
        conn.execute(stmt, records)
    return len(records)
