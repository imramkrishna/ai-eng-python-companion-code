"""A tamper-evident, append-only audit trail for agent actions."""

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

GENESIS = "0" * 64
LOCK_ID = 36_0001  # advisory lock key: serializes writers to the chain


def entry_hash(
    prev_hash: str,
    seq: int,
    created_at: datetime,
    request_id: str,
    actor: str,
    action: str,
    payload: dict[str, Any],
) -> str:
    """SHA-256 over the previous hash plus a canonical encoding of the row."""
    body = json.dumps(
        {
            "seq": seq,
            "created_at": created_at.astimezone(UTC).isoformat(),
            "request_id": request_id,
            "actor": actor,
            "action": action,
            "payload": payload,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256((prev_hash + body).encode()).hexdigest()


def append(
    conn: psycopg.Connection,
    request_id: str,
    actor: str,
    action: str,
    payload: dict[str, Any],
) -> str:
    """Add one entry, chained to the previous one. Returns its hash."""
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_ID,))
        last = conn.execute(
            "SELECT seq, hash FROM agent_audit ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        seq, prev = (last[0] + 1, last[1]) if last else (1, GENESIS)
        now = datetime.now(UTC)
        digest = entry_hash(prev, seq, now, request_id, actor, action, payload)
        conn.execute(
            "INSERT INTO agent_audit VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (seq, now, request_id, actor, action, Jsonb(payload), prev, digest),
        )
    return digest


@dataclass
class Verdict:
    ok: bool
    checked: int
    problem: str = ""


def verify(conn: psycopg.Connection) -> Verdict:
    """Recompute every hash from the rows; report the first break."""
    prev, expected_seq = GENESIS, 1
    rows = conn.execute(
        "SELECT seq, created_at, request_id, actor, action, payload, prev_hash, hash"
        " FROM agent_audit ORDER BY seq"
    )
    for seq, created, rid, actor, action, payload, prev_hash, stored in rows:
        if seq != expected_seq:
            return Verdict(False, seq - 1, f"gap: expected seq {expected_seq}")
        if prev_hash != prev:
            return Verdict(False, seq - 1, f"seq {seq}: broken link")
        if entry_hash(prev, seq, created, rid, actor, action, payload) != stored:
            return Verdict(False, seq - 1, f"seq {seq}: contents changed")
        prev, expected_seq = stored, seq + 1
    return Verdict(True, expected_seq - 1)
