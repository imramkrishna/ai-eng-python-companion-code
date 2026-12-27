"""Row-level security on chunks, tested against the real c38 database."""

import psycopg
import pytest

from services.atlas_ai.security.tenancy import APP_URL, tenant_connection

# The query a buggy endpoint might run: no owner filter at all
ALL_CHUNKS = "SELECT DISTINCT owner_id FROM chunks"


def test_each_tenant_sees_only_its_rows() -> None:
    for owner in (1, 2):
        with tenant_connection(owner) as conn:
            assert conn.execute(ALL_CHUNKS).fetchall() == [(owner,)]


def test_no_tenant_set_means_no_rows() -> None:
    with psycopg.connect(APP_URL) as conn:
        assert conn.execute("SELECT count(*) FROM chunks").fetchone() == (0,)


def test_cannot_insert_into_another_tenant() -> None:
    with tenant_connection(2) as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute(
                "INSERT INTO chunks (document_id, owner_id, chunk_index, content)"
                " VALUES (999, 1, 0, 'planted by tenant 2')"
            )


def test_app_role_cannot_bypass_rls() -> None:
    with psycopg.connect(APP_URL) as conn:
        row = conn.execute(
            "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
        ).fetchone()
    assert row == (False, False)
