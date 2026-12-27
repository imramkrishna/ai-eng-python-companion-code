"""Run a search that forgot its owner filter, as three different callers."""

import psycopg

from services.atlas_ai.security.tenancy import tenant_connection

BUGGY_SEARCH = """SELECT owner_id, metadata->>'source' AS source FROM chunks
WHERE tsv @@ to_tsquery('english', %s) ORDER BY id LIMIT 3"""


def show(label: str, conn: psycopg.Connection) -> None:
    rows = conn.execute(BUGGY_SEARCH, ("sensor | drift",)).fetchall()
    print(f"{label}:")
    for owner, source in rows:
        print(f"  owner={owner} {source}")


for owner in (1, 2):
    with tenant_connection(owner) as conn:
        show(f"atlas_app as owner {owner}", conn)
with psycopg.connect("postgresql://postgres:postgres@localhost:5432/c38") as conn:
    show("postgres (superuser)", conn)
