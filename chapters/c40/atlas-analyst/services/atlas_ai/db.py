"""Connections: read-write to the atlas database, read-only to the warehouse."""

import psycopg

from .settings import get_ai_settings


def connect() -> psycopg.Connection:
    return psycopg.connect(get_ai_settings().database_url)


def connect_warehouse() -> psycopg.Connection:
    conn = psycopg.connect(get_ai_settings().warehouse_url)
    # Belt and braces: the pulse_reader role has SELECT only (Chapter 32), and
    # the session refuses writes even if someone points this at a superuser.
    conn.execute("SET default_transaction_read_only = on")
    conn.execute("SET statement_timeout = '5s'")
    conn.commit()
    return conn
