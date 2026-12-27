"""The same search with bound parameters and a safe ORDER BY."""

import psycopg
from psycopg import sql

DSN = "postgresql://postgres:postgres@localhost:5432/c37"
SORTABLE = {"id", "title"}


def search_documents(
    conn: psycopg.Connection, owner_id: int, term: str, order_by: str = "id"
) -> list:
    if order_by not in SORTABLE:  # identifiers cannot be parameters: allow-list
        raise ValueError(f"cannot sort by {order_by!r}")
    query = sql.SQL(
        "SELECT id, title FROM documents "
        "WHERE owner_id = %s AND title ILIKE %s ORDER BY {}"
    ).format(sql.Identifier(order_by))
    return conn.execute(query, (owner_id, f"%{term}%")).fetchall()


if __name__ == "__main__":
    with psycopg.connect(DSN) as conn:
        print("normal:   ", search_documents(conn, 1, "sensor"))
        rows = search_documents(conn, 1, "' OR 1=1 --")
        print("tautology:", [title for _, title in rows])
        union = "zzz' UNION SELECT id, username FROM users --"
        print("union:    ", search_documents(conn, 1, union))
        try:
            search_documents(conn, 1, "", order_by="(SELECT 1)")
        except ValueError as exc:
            print("order_by: ", exc)
