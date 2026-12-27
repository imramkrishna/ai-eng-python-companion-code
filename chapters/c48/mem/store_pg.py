import os
import time

from langgraph.store.postgres import PostgresStore

from fake_embed import DIMS, embed

DB_URL = os.environ.get(
    "MEMORY_DB_URL", "postgresql://postgres:postgres@localhost:5432/c48"
)

index = {"dims": DIMS, "embed": embed, "fields": ["text"], "distance_type": "cosine"}
ttl = {"default_ttl": 60 * 24 * 90, "refresh_on_read": True}  # minutes: 90 days

with PostgresStore.from_conn_string(DB_URL, index=index, ttl=ttl) as store:
    store.setup()  # creates/migrates store tables + vector index; idempotent
    ns = ("memories", "user-42")
    store.put(ns, "units", {"text": "Prefers PM2.5 in µg/m³, never AQI numbers"})
    store.put(ns, "city", {"text": "Works on the Dharan station, asks about Dharan"})
    store.put(ns, "otp", {"text": "One-time code 481920"}, index=False, ttl=0.05)

    hits = store.search(ns, query="how should I show pollution numbers", limit=1)
    print("best match:", hits[0].key, f"{hits[0].score:.2f}")
    print(
        "filter:",
        [h.key for h in store.search(ns, filter={"text": "One-time code 481920"})],
    )
    time.sleep(4)
    print("swept:", store.sweep_ttl(), "expired rows")
    print("otp after ttl:", store.get(ns, "otp"))
