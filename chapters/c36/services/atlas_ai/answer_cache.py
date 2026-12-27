"""Exact-match answer cache: identical request in, stored answer out."""

import hashlib
import json

import redis

from .metrics import CACHE_LOOKUPS


def cache_key(**parts: object) -> str:
    """A stable key from everything that can change the answer."""
    canonical = json.dumps(parts, sort_keys=True, separators=(",", ":"))
    return "atlas:answer:" + hashlib.sha256(canonical.encode()).hexdigest()


class AnswerCache:
    def __init__(self, r: redis.Redis, ttl_s: int = 3600) -> None:
        self.r, self.ttl_s = r, ttl_s

    def get(self, key: str) -> dict | None:
        raw = self.r.get(key)
        CACHE_LOOKUPS.labels("hit" if raw else "miss").inc()
        return json.loads(raw) if raw else None

    def put(self, key: str, value: dict) -> None:
        self.r.set(key, json.dumps(value), ex=self.ttl_s)
