"""Read query plans for the two most common Pulse access patterns."""

from sqlalchemy import text

from pulse.db import make_engine

engine = make_engine("postgresql+psycopg://postgres:postgres@localhost:5432/c08")

QUERIES = {
    "one city, one week": "SELECT time, pm2_5 FROM readings WHERE city = 'Dharan'"
    " AND time >= '2025-12-01' AND time < '2025-12-08'",
    "all cities, one day": "SELECT city, pm2_5 FROM readings"
    " WHERE time >= '2025-12-24' AND time < '2025-12-25'",
}


def show_plan(conn, sql: str) -> None:
    plan = conn.execute(text(f"EXPLAIN (ANALYZE, COSTS OFF) {sql}")).scalars()
    for line in plan:
        print("  " + (line if len(line) <= 80 else line[:77] + "..."))


with engine.begin() as conn:
    for label, sql in QUERIES.items():
        print(label)
        show_plan(conn, sql)
    conn.execute(text("DROP INDEX ix_readings_time"))  # DDL is transactional here
    print("all cities, one day -- without ix_readings_time")
    show_plan(conn, QUERIES["all cities, one day"])
    conn.rollback()  # undo the DROP: the index was never really gone
