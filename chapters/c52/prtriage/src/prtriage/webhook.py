"""GitHub webhook receiver and approval API for the triage agent."""

import hashlib
import hmac
import json
import logging
from contextlib import AsyncExitStack, asynccontextmanager
from typing import Annotated, Literal

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request
from fastmcp import Client
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.types import Command
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel

from prtriage.classify import RuleClassifier
from prtriage.graph import TriageDeps, build_graph, thread_id
from prtriage.settings import get_settings

log = logging.getLogger(__name__)
TRIGGERS = {"opened", "reopened", "synchronize", "ready_for_review"}
RUNS_SCHEMA = """
CREATE TABLE IF NOT EXISTS triage_runs (
    id          serial PRIMARY KEY,
    thread_id   text NOT NULL UNIQUE,
    delivery_id text NOT NULL,
    repo        text NOT NULL,
    pr          integer NOT NULL,
    status      text NOT NULL,
    request     jsonb,
    decided_by  text,
    updated_at  timestamptz NOT NULL DEFAULT now()
);
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    async with AsyncExitStack() as stack:
        pool = await stack.enter_async_context(
            AsyncConnectionPool(
                s.database_url,
                open=False,
                kwargs={
                    "autocommit": True,
                    "prepare_threshold": 0,
                    "row_factory": dict_row,
                },
            )
        )
        saver = AsyncPostgresSaver(pool)
        await saver.setup()
        async with pool.connection() as conn:
            await conn.execute(RUNS_SCHEMA)
        reader = Client(s.mcp_url, auth=s.mcp_read_token.get_secret_value())
        writer = Client(s.mcp_url, auth=s.mcp_write_token.get_secret_value())
        await stack.enter_async_context(reader)
        await stack.enter_async_context(writer)
        app.state.pool = pool
        app.state.graph = build_graph().compile(checkpointer=saver)
        app.state.deps = TriageDeps(reader, writer, RuleClassifier())
        yield


app = FastAPI(title="PR triage", lifespan=lifespan)


def signature_ok(secret: str, body: bytes, header: str | None) -> bool:
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={digest}", header or "")


async def set_run(pool: AsyncConnectionPool, run_id: int, **fields) -> None:
    sets = ", ".join(f"{k} = %({k})s" for k in fields)
    fields = {k: Jsonb(v) if isinstance(v, dict) else v for k, v in fields.items()}
    async with pool.connection() as conn:
        await conn.execute(
            f"UPDATE triage_runs SET {sets}, updated_at = now() WHERE id = %(id)s",
            {**fields, "id": run_id},
        )


async def start_triage(app: FastAPI, run_id: int, tid: str, repo: str, n: int) -> None:
    config = {"configurable": {"thread_id": tid}}
    try:
        out = await app.state.graph.ainvoke(
            {"repo": repo, "number": n}, config, context=app.state.deps, version="v2"
        )
        await set_run(
            app.state.pool,
            run_id,
            status="awaiting_approval",
            request=out.interrupts[0].value,
        )
    except Exception:
        log.exception("triage failed for %s", tid)
        await set_run(app.state.pool, run_id, status="failed")


@app.post("/webhooks/github", status_code=202)
async def github_webhook(
    request: Request,
    background: BackgroundTasks,
    x_github_event: Annotated[str, Header()],
    x_github_delivery: Annotated[str, Header()],
    x_hub_signature_256: Annotated[str | None, Header()] = None,
) -> dict:
    s = get_settings()
    body = await request.body()  # verify the raw bytes, before parsing JSON
    if not signature_ok(s.webhook_secret.get_secret_value(), body, x_hub_signature_256):
        raise HTTPException(401, "bad signature")
    if x_github_event == "ping":
        return {"status": "pong"}
    payload = json.loads(body)
    pr, repo = payload.get("pull_request", {}), payload["repository"]["full_name"]
    if (
        x_github_event != "pull_request"
        or payload.get("action") not in TRIGGERS
        or pr.get("draft")
        or repo not in s.allowed_repos
    ):
        return {"status": "ignored"}
    tid = thread_id(repo, pr["number"], pr["head"]["sha"])
    async with request.app.state.pool.connection() as conn:
        row = await (
            await conn.execute(
                """INSERT INTO triage_runs (thread_id, delivery_id, repo, pr, status)
                   VALUES (%s, %s, %s, %s, 'queued')
                   ON CONFLICT (thread_id) DO NOTHING RETURNING id""",
                (tid, x_github_delivery, repo, pr["number"]),
            )
        ).fetchone()
    if row is None:  # redelivery, or a second event for the same head commit
        return {"status": "duplicate", "thread_id": tid}
    background.add_task(start_triage, request.app, row["id"], tid, repo, pr["number"])
    return {"status": "queued", "run_id": row["id"], "thread_id": tid}


def require_approver(authorization: Annotated[str, Header()] = "") -> None:
    expected = f"Bearer {get_settings().approver_token.get_secret_value()}"
    if not hmac.compare_digest(authorization, expected):
        raise HTTPException(401, "approver token required")


class Decision(BaseModel):
    action: Literal["approve", "edit", "reject"]
    approver: str
    labels: list[str] | None = None
    reviewers: list[str] | None = None
    comment: str | None = None
    reason: str | None = None


@app.get("/triage/pending", dependencies=[Depends(require_approver)])
async def pending(request: Request) -> list[dict]:
    async with request.app.state.pool.connection() as conn:
        cur = await conn.execute(
            "SELECT id, thread_id, request FROM triage_runs"
            " WHERE status = 'awaiting_approval' ORDER BY id"
        )
        return await cur.fetchall()


@app.post("/triage/{run_id}/decision", dependencies=[Depends(require_approver)])
async def decide(run_id: int, decision: Decision, request: Request) -> dict:
    pool = request.app.state.pool
    async with pool.connection() as conn:
        # Claim the run atomically so two approvers cannot both resume it.
        row = await (
            await conn.execute(
                """UPDATE triage_runs SET status = 'applying', decided_by = %s
                   WHERE id = %s AND status = 'awaiting_approval'
                     AND request->>'author' <> %s
                   RETURNING thread_id""",
                (decision.approver, run_id, decision.approver),
            )
        ).fetchone()
    if row is None:
        raise HTTPException(409, "run is not awaiting approval, or you wrote the PR")
    config = {"configurable": {"thread_id": row["thread_id"]}}
    try:
        out = await request.app.state.graph.ainvoke(
            Command(resume=decision.model_dump(exclude_none=True)),
            config,
            context=request.app.state.deps,
            version="v2",
        )
    except Exception:
        await set_run(pool, run_id, status="failed")
        raise
    await set_run(pool, run_id, status=out.value["status"])
    return {
        "run_id": run_id,
        "status": out.value["status"],
        "applied": [a["tool"] for a in out.value.get("applied", [])],
    }
