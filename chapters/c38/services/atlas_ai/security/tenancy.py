"""Connections that Postgres row-level security confines to one owner."""

import os
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg

APP_URL = os.environ.get(
    "ATLAS_APP_URL", "postgresql://atlas_app:app@localhost:5432/c38"
)


@contextmanager
def tenant_connection(
    owner_id: int, url: str = APP_URL
) -> Iterator[psycopg.Connection]:
    """Open a connection as atlas_app with app.owner_id pinned for its lifetime."""
    if not isinstance(owner_id, int) or owner_id <= 0:
        raise ValueError(f"invalid owner_id: {owner_id!r}")
    with psycopg.connect(url) as conn:
        # is_local=false: the setting lasts for the session, not one transaction.
        # Safe here because the connection is closed, never returned to a pool.
        conn.execute("SELECT set_config('app.owner_id', %s, false)", (str(owner_id),))
        conn.commit()
        yield conn
