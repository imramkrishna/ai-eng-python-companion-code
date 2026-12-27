"""Bulk-load readings with PostgreSQL COPY via psycopg, plain and as an upsert."""

from collections.abc import Iterator

import pandas as pd
import psycopg

from pulse.db import MEASURES

COLUMNS = ["city", "time", *MEASURES]
COLUMN_LIST = ", ".join(COLUMNS)


def _rows(df: pd.DataFrame) -> Iterator[tuple]:
    clean = df[COLUMNS].astype(object).where(df[COLUMNS].notna(), None)
    return clean.itertuples(index=False, name=None)  # plain tuples, NaN -> None


def copy_readings(conn: psycopg.Connection, df: pd.DataFrame) -> int:
    """Append rows with COPY. Fast, but fails on any duplicate key."""
    with conn.cursor() as cur:
        with cur.copy(f"COPY readings ({COLUMN_LIST}) FROM STDIN") as copy:
            for row in _rows(df):
                copy.write_row(row)
        return cur.rowcount


def copy_upsert_readings(conn: psycopg.Connection, df: pd.DataFrame) -> int:
    """COPY into a temporary staging table, then upsert from it in one statement."""
    updates = ", ".join(f"{m} = EXCLUDED.{m}" for m in MEASURES)
    changed = " OR ".join(
        f"readings.{m} IS DISTINCT FROM EXCLUDED.{m}" for m in MEASURES
    )
    with conn.cursor() as cur:
        cur.execute(
            "CREATE TEMP TABLE readings_stage"
            " (LIKE readings INCLUDING DEFAULTS) ON COMMIT DROP"
        )
        with cur.copy(f"COPY readings_stage ({COLUMN_LIST}) FROM STDIN") as copy:
            for row in _rows(df):
                copy.write_row(row)
        cur.execute(
            f"INSERT INTO readings ({COLUMN_LIST})"
            f" SELECT {COLUMN_LIST} FROM readings_stage"
            f" ON CONFLICT (city, time) DO UPDATE SET {updates}, updated_at = now()"
            f" WHERE {changed}"
        )
        return cur.rowcount
