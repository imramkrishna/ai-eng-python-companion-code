"""Archive raw Open-Meteo responses as documents (PyMongo API, run on mongomock)."""

import json
from datetime import UTC, datetime
from pathlib import Path

import mongomock  # in-memory stand-in; use pymongo.MongoClient(url) in production
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError

RAW_DIR = Path("data/raw/openmeteo")

client = mongomock.MongoClient()  # pymongo.MongoClient("mongodb://localhost:27017")
raw = client["pulse"]["raw_responses"]  # database and collection appear on first write
raw.create_index(
    [("source", ASCENDING), ("city", ASCENDING), ("year", ASCENDING)], unique=True
)

docs = []
for path in sorted(RAW_DIR.glob("*_2025.json")):
    kind, city, year = path.stem.split("_")  # e.g. air_kathmandu_2025
    docs.append(
        {
            "source": f"openmeteo-{kind}",
            "city": city.title(),
            "year": int(year),
            "fetched_at": datetime.now(UTC),
            "payload": json.loads(path.read_text()),  # stored exactly as received
        }
    )
result = raw.insert_many(docs)
print("inserted:", len(result.inserted_ids), "documents")

try:
    raw.insert_one({k: v for k, v in docs[0].items() if k != "_id"})
except DuplicateKeyError:
    print("duplicate rejected by the unique index")

# Query into nested fields with dot notation; project only what you need
high = raw.find(
    {"source": "openmeteo-weather", "payload.elevation": {"$gt": 500}},
    {"_id": 0, "city": 1, "payload.elevation": 1},
).sort("payload.elevation", DESCENDING)
for doc in high:
    print(doc)

# Re-fetching a response: replace the payload, or insert if it was never stored
update = raw.update_one(
    {"source": "openmeteo-air", "city": "Dharan", "year": 2025},
    {"$set": {"fetched_at": datetime.now(UTC)}, "$inc": {"fetch_count": 1}},
    upsert=True,
)
print("matched:", update.matched_count, "modified:", update.modified_count)

pipeline = [
    {"$match": {"source": "openmeteo-air"}},
    {
        "$project": {
            "_id": 0,
            "city": 1,
            "worst_pm25": {"$max": "$payload.hourly.pm2_5"},
        }
    },
    {"$sort": {"worst_pm25": -1}},
    {"$limit": 3},
]
for doc in raw.aggregate(pipeline):
    print(doc)
