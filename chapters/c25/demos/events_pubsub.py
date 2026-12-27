"""Fan-out events with Redis pub/sub vs. work distribution with a Redis list."""

import json
import threading
import time

import redis

r = redis.Redis.from_url("redis://localhost:6379/9", decode_responses=True)


def subscriber(name: str) -> None:
    pubsub = r.pubsub(ignore_subscribe_messages=True)
    pubsub.subscribe("atlas.events")
    for message in pubsub.listen():
        event = json.loads(message["data"])
        print(f"[{name}] got {event['type']} for document {event['document_id']}")
        if event["type"] == "shutdown":
            break


def worker(name: str) -> None:
    while (item := r.brpop(["atlas.jobs"], timeout=1)) is not None:
        print(f"[{name}] took job {item[1]}")
        time.sleep(0.05)  # pretend to work so jobs spread across workers


# --- pub/sub: every subscriber sees every event ---
subs = [threading.Thread(target=subscriber, args=(n,)) for n in ("search", "notify")]
for t in subs:
    t.start()
time.sleep(0.2)  # subscribers must be listening BEFORE we publish
for event in ({"type": "document.ready", "document_id": 1},
              {"type": "shutdown", "document_id": 0}):
    receivers = r.publish("atlas.events", json.dumps(event))
    print(f"published {event['type']} to {receivers} subscribers")
    time.sleep(0.1)
for t in subs:
    t.join()

# --- queue: each job goes to exactly one worker ---
r.delete("atlas.jobs")
r.lpush("atlas.jobs", *[f"doc-{i}" for i in range(1, 5)])
workers = [threading.Thread(target=worker, args=(n,)) for n in ("w1", "w2")]
for t in workers:
    t.start()
for t in workers:
    t.join()
print("late publish reached", r.publish("atlas.events", "{}"), "subscribers")
