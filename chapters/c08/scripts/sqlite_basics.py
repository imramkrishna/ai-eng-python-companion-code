"""A DB-API refresher with the standard library's sqlite3 driver."""

import sqlite3
from pathlib import Path

DB_PATH = Path("data/pulse_demo.sqlite")

STATIONS = [
    ("Kathmandu", "Bagmati", 27.7172, 85.3240, 1400),
    ("Pokhara", "Gandaki", 28.2096, 83.9856, 822),
    ("Biratnagar", "Koshi", 26.4525, 87.2718, 72),
    ("Bharatpur", "Bagmati", 27.6833, 84.4333, 208),
    ("Dharan", "Koshi", 26.8125, 87.2836, 349),
]


def main() -> None:
    DB_PATH.unlink(missing_ok=True)  # start fresh on every run
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE stations (
                name        TEXT PRIMARY KEY,
                province    TEXT NOT NULL,
                latitude    REAL NOT NULL,
                longitude   REAL NOT NULL,
                elevation_m INTEGER NOT NULL
            )
            """
        )
        cur.executemany("INSERT INTO stations VALUES (?, ?, ?, ?, ?)", STATIONS)
        conn.commit()  # nothing is durable until the transaction commits

        cur.execute(
            "SELECT name, elevation_m FROM stations WHERE elevation_m > ? "
            "ORDER BY elevation_m DESC",
            (300,),  # parameters always travel as a sequence, even just one
        )
        print("fetchall ->", cur.fetchall())

        cur.execute("SELECT count(*) FROM stations WHERE province = :p", {"p": "Koshi"})
        (n_koshi,) = cur.fetchone()
        print("Koshi stations:", n_koshi)
        print("description:", [col[0] for col in cur.description])
    finally:
        conn.close()


if __name__ == "__main__":
    main()
