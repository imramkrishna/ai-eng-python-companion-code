"""Transactions and row factories with sqlite3."""

import sqlite3
from contextlib import closing

NEW_STATIONS = [
    ("Janakpur", "Madhesh", 26.7288, 85.9263, 74),
    ("Pokhara", "Gandaki", 28.2096, 83.9856, 822),  # duplicate primary key!
]


def count(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT count(*) FROM stations").fetchone()[0]


with closing(sqlite3.connect("data/pulse_demo.sqlite", autocommit=False)) as conn:
    print("before:", count(conn))
    try:
        with conn:  # commit on success, roll back on exception
            conn.executemany(
                "INSERT INTO stations VALUES (?, ?, ?, ?, ?)", NEW_STATIONS
            )
    except sqlite3.IntegrityError as exc:
        print("rolled back:", exc)
    print("after: ", count(conn))  # Janakpur is gone too: all or nothing

    conn.row_factory = sqlite3.Row  # rows become name-addressable
    row = conn.execute(
        "SELECT name, elevation_m FROM stations ORDER BY elevation_m LIMIT 1"
    ).fetchone()
    print(row["name"], row["elevation_m"], dict(row))
