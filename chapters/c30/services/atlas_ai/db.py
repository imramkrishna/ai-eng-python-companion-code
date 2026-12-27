"""Postgres connections for the AI service, with the pgvector type registered."""

import psycopg
from pgvector.psycopg import register_vector

from .settings import get_ai_settings


def connect(url: str | None = None) -> psycopg.Connection:
    conn = psycopg.connect(url or get_ai_settings().database_url)
    register_vector(conn)  # numpy arrays <-> vector columns
    return conn
