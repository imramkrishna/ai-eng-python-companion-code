import pytest
from sqlalchemy.exc import OperationalError

from agents.sql_tools import (
    UnsafeQueryError,
    make_reader_engine,
    run_sql,
    validate_sql,
)


@pytest.fixture(scope="module")
def engine():
    return make_reader_engine()


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM readings",
        "SELECT 1; DROP TABLE readings",
        "WITH d AS (DELETE FROM readings RETURNING *) SELECT * FROM d",
        "SELECT * FROM staff_contacts",
        "SELECT * FROM pg_catalog.pg_user",
        "SELECT set_config('statement_timeout', '0', false)",
        "SELECT pg_sleep(10)",
        "SELEC city FROM readings",
    ],
)
def test_rejects_unsafe_sql(sql):
    with pytest.raises(UnsafeQueryError):
        validate_sql(sql)


def test_limit_is_added_and_capped():
    assert validate_sql("SELECT city FROM cities").endswith("LIMIT 50")
    assert validate_sql("SELECT city FROM cities LIMIT 500").endswith("LIMIT 50")
    assert validate_sql("SELECT city FROM cities LIMIT 3").endswith("LIMIT 3")


def test_run_sql_returns_rows(engine):
    out = run_sql(engine, "SELECT count(*) AS n FROM cities")
    assert out.splitlines()[:2] == ["n", "5"]


def test_slow_query_is_cancelled(engine):
    with pytest.raises(OperationalError, match="statement timeout"):
        run_sql(engine, "SELECT count(*) FROM readings a CROSS JOIN readings b")
