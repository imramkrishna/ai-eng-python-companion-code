"""Append-only audit log that doubles as the idempotency store for write tools."""

from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

SCHEMA = """
CREATE TABLE IF NOT EXISTS triage_audit (
    id              bigserial PRIMARY KEY,
    at              timestamptz NOT NULL DEFAULT now(),
    actor           text NOT NULL,
    tool            text NOT NULL,
    repo            text NOT NULL,
    pr              integer NOT NULL,
    idempotency_key text NOT NULL UNIQUE,
    args            jsonb NOT NULL,
    status          text NOT NULL CHECK (status IN ('started', 'ok', 'error')),
    result          jsonb
);
"""


@dataclass
class Claim:
    id: int
    replay: dict[str, Any] | None  # stored result when the key already succeeded


class AuditLog:
    def __init__(self, conninfo: str) -> None:
        self.conninfo = conninfo

    async def _connect(self) -> psycopg.AsyncConnection:
        return await psycopg.AsyncConnection.connect(
            self.conninfo, autocommit=True, row_factory=dict_row
        )

    async def setup(self) -> None:
        async with await self._connect() as conn:
            await conn.execute(SCHEMA)

    async def claim(
        self, *, key: str, actor: str, tool: str, repo: str, pr: int, args: dict
    ) -> Claim:
        """Record intent before calling GitHub. A key that already succeeded
        returns its stored result instead of permission to write again."""
        async with await self._connect() as conn:
            row = await (
                await conn.execute(
                    """INSERT INTO triage_audit
                         (actor, tool, repo, pr, idempotency_key, args, status)
                       VALUES (%s, %s, %s, %s, %s, %s, 'started')
                       ON CONFLICT (idempotency_key) DO NOTHING
                       RETURNING id""",
                    (actor, tool, repo, pr, key, Jsonb(args)),
                )
            ).fetchone()
            if row:
                return Claim(row["id"], None)
            old = await (
                await conn.execute(
                    "SELECT id, status, result FROM triage_audit"
                    " WHERE idempotency_key = %s",
                    (key,),
                )
            ).fetchone()
            if old["status"] == "ok":
                return Claim(old["id"], old["result"])
            if old["status"] == "started":
                raise RuntimeError(f"write {key!r} is already in progress")
            await conn.execute(  # a previous attempt failed: retry it
                "UPDATE triage_audit SET status = 'started', at = now() WHERE id = %s",
                (old["id"],),
            )
            return Claim(old["id"], None)

    async def finish(self, claim_id: int, status: str, result: dict) -> None:
        async with await self._connect() as conn:
            await conn.execute(
                "UPDATE triage_audit SET status = %s, result = %s WHERE id = %s",
                (status, Jsonb(result), claim_id),
            )
