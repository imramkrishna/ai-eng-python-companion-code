"""Stand-in for Chapter 8's pulse.db (only what this chapter uses)."""

from sqlalchemy import Engine, create_engine


def make_engine(url: str) -> Engine:
    return create_engine(url, pool_pre_ping=True)
