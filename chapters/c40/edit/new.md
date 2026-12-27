::: chapter 40 | Capstone | Capstone Projects | Two complete projects written as professional specs, with milestones, acceptance tests and rubrics, and a working Atlas Analyst skeleton that answers its first question end to end.

Real projects do not arrive as finished modules. They arrive as a sentence from a manager ("can we get monthly air-quality reports out of the sensor data?") or a line in a course outline ("mini project: full pipeline"), and the first hard problem is not code. It is deciding what "done" means, in what order to build, and how to prove to someone else that the result works.

This chapter gives you two capstones, written the way a tech lead hands work to a team. **Pulse** is the applied data pipeline from Parts II and III, packaged as the ENCT 325 mini project. **Atlas Analyst** is the full-stack AI assistant from Parts IV to VI: Django, DRF, a FastAPI AI service, Celery, Postgres with pgvector, RAG over Pulse Labs documents and a read-only SQL agent over the Pulse warehouse, evaluated, observed and deployed.

Each gets a spec, architecture, milestones, acceptance tests and a rubric; Atlas Analyst also gets a running *walking skeleton*: every layer wired together with the simplest possible stand-ins and a fake model, so one real question travels from a JWT-authenticated request through Django, the AI service, a LangGraph workflow, retrieval and a warehouse query, and back. You start from something that works and replace one stub at a time.

:::syllabus
ENCT 325 — 5.6 and 6.7 Case studies · Tutorial 12 Mini case study · Practical 8 Mini project (full pipeline)
Web Technology — 6.1 Full-stack development · 6.2 Testing and QA · 6.3 DevOps and CI/CD
:::

## What you will learn

- Turn a vague project request into a spec with scope, non-goals, acceptance tests and a rubric.
- Plan the Pulse data pipeline capstone as weekly milestones that each end in a demo.
- Design Atlas Analyst as a multi-tenant, evaluated and observable full-stack AI product.
- Build and run a walking skeleton that pushes one question through every layer offline.
- Package either project with a README a reviewer can run in ten minutes.

## How to run a capstone

A capstone fails in one of two ways. Either it never converges, because each layer is perfected in isolation and nothing connects until the last week, or it converges on the wrong thing, because nobody wrote down what "working" means. Four artifacts prevent both.

The **spec** says what the system does, for whom, and what it deliberately does not do; "no user-facing dashboard" is a decision that saves two weeks. The **walking skeleton** (Alistair Cockburn's term) is the thinnest version of the whole system that runs end to end: every component exists, most are stubs, and data flows through all of them. **Milestones** grow the skeleton one layer at a time, each ending in something you can show. **Acceptance tests and a rubric** turn "done" into checks a reviewer can run without trusting your word.

{{BLOCK:The capstone loop: integrate first, then deepen one layer per milestone.}}

The loop has one rule: **the main branch always runs end to end**. A milestone that breaks the smoke test is not finished, however good the new component looks in isolation.

A good acceptance criterion is observable from outside the code, binary and cheap to check. "The cleaning pipeline is robust" fails all three; "running `pulse-etl run --date 2025-03-01` twice leaves exactly five `daily_city_stats` rows for that day" passes all three. For AI features, keep Chapter 35's split: *tests* are contracts that always pass (a user never sees another tenant's documents), while *evals* are measurements with thresholds (recall@3 of at least 0.90). Mixing them produces flaky tests or untested invariants.

## Capstone 1: the Pulse applied data pipeline

This is the ENCT 325 mini project (Practical 8). You built every piece in Chapters 3 to 19; the capstone assembles them into one product that runs unattended and proves its own correctness.

### The spec

**Product.** Pulse collects hourly weather and air-quality data for Kathmandu, Pokhara, Biratnagar, Bharatpur and Dharan, cleans and stores it, analyzes it, and publishes a monthly air-quality report as Excel, HTML and PDF without anyone pressing a button. **Users:** an analyst who reads the report and explores the warehouse, and an operator who is alerted when a run fails.

**Data sources.** The Open-Meteo forecast/archive API (`temperature_2m`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m`) and air-quality API (`pm2_5`, `pm10`), requested with `timezone=Asia/Kathmandu`; both are free and keyless. The companion repository ships a synthetic sample shaped exactly like the real responses, so the project also runs offline. The Chapter 9 scraped bulletin and Chapter 11 legacy CSV add messy sources.

| # | Required feature | Built in |
|---|---|---|
| F1 | API ingestion with timeouts, retries, caching | Ch 9, 18 |
| F2 | Scraped bulletin and legacy CSV as extra `DataSource`s | Ch 4, 9, 11 |
| F3 | Reusable `CleaningPipeline` with a per-step report | Ch 11 |
| F4 | Warehouse: `readings`, `daily_city_stats`, `pipeline_runs` | Ch 8, 17 |
| F5 | Idempotent `run_pipeline(run_date)` and the `pulse-etl` CLI | Ch 17 |
| F6 | Automated EDA report and statistics | Ch 13, 14 |
| F7 | Static and interactive charts plus a dashboard | Ch 15 |
| F8 | Scheduler with retries, alerting and logs | Ch 18 |
| F9 | Monthly Excel/HTML/PDF via `build_report` | Ch 19 |
| F10 | Optional: model-written narrative that cannot invent numbers | Ch 28 |

**Non-goals.** No web front end, no real-time streaming, no multi-user access control. They make good stretch goals precisely because the core does not depend on them.

### Architecture

The pipeline is a chain of small, separately testable stages around one database. The scheduler only ever calls `run_pipeline` and `build_report`.

{{BLOCK:Pulse capstone architecture. Every stage reads and writes through the warehouse or the lake.}}

### Repository layout

Use a `uv` project with `src/pulse/` holding the modules from earlier chapters under their canonical names (a grader should find `run_pipeline` in `etl.py`, not in `main2.py`), plus `tests/`, a `Makefile` whose `make all` ingests, tests, reports and archives (Chapter 19), a committed `.env.example`, a git-ignored `reports/`, and `notebooks/` for exploration only. 
Notebooks are where you discover what to build; modules are where it lives. A chart that exists only in a notebook cell is not automated, and F9 fails.

## Building Pulse in milestones

Six weeks is realistic part-time, and maps onto a semester project:

| Week | Milestone | Demo at the end |
|---|---|---|
| 1 | Skeleton: one city, one day, file source to Postgres | Row counts in `readings` |
| 2 | All sources; cleaning pipeline with report | Per-step cleaning report |
| 3 | Daily stats, run ledger, backfill, validation | 2025 backfill, ledger query |
| 4 | EDA report, statistics, charts, dashboard | EDA HTML and figure set |
| 5 | Scheduler, retries, alerts; `build_report` | Excel, HTML and PDF on disk |
| 6 | Acceptance tests green, README, demo rehearsal | The full demo script |

Week 1 is Pulse's walking skeleton: `OpenMeteoFileSource` for Kathmandu, an empty cleaning pipeline, `load` into `readings`, run from the CLI. It surfaces every configuration problem in the first week instead of the last.

### Acceptance tests

These tests describe the finished product from outside. Write them in week 1, mark them `xfail` until their milestone lands, and watch them turn green. They use only the public names from Chapters 3, 17 and 19, so they also check that you kept the canonical API.

```python title="tests/test_acceptance.py"
"""Pulse capstone acceptance tests: the product, seen from outside."""

from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import Engine, text

from pulse.aqi import pm25_category
from pulse.db import make_engine
from pulse.etl import run_pipeline
from pulse.report import build_report

DAY = date(2025, 3, 1)


@pytest.fixture(scope="module")
def engine() -> Engine:
    # A throwaway database, created and migrated by `make test`.
    return make_engine("postgresql+psycopg://postgres:postgres@localhost/pulse_test")


def count(engine: Engine, sql: str, **params: object) -> int:
    with engine.connect() as conn:
        return conn.execute(text(sql), params).scalar_one()


def test_rerunning_a_day_is_idempotent(engine: Engine) -> None:
    assert run_pipeline(DAY, engine=engine).status == "success"
    run_pipeline(DAY, engine=engine)
    n = count(engine, "SELECT count(*) FROM readings WHERE time::date = :d", d=DAY)
    assert n == 5 * 24
    n = count(engine, "SELECT count(*) FROM daily_city_stats WHERE date = :d", d=DAY)
    assert n == 5


@pytest.mark.parametrize(
    ("value", "expected"),
    [(9.0, "Good"), (9.1, "Moderate"), (35.5, "Unhealthy for Sensitive Groups")],
)
def test_aqi_breakpoints_match_epa_2024(value: float, expected: str) -> None:
    assert pm25_category(value) == expected


def test_monthly_report_has_three_formats(engine: Engine, tmp_path: Path) -> None:
    files = build_report(engine, tmp_path, "2025-03")
    assert {"xlsx", "html", "pdf"} <= files.keys()
    assert files["pdf"].read_bytes().startswith(b"%PDF-")
```

The idempotency test is the most valuable one. Scheduled jobs *will* be rerun, by a retry, a confused operator or a catch-up after downtime, and a pipeline that double-counts on rerun corrupts every downstream report. Point these tests at a throwaway database such as `pulse_test`, never at the warehouse you demo from.

### Grading rubric

The weights favor what distinguishes engineering from scripting: automation, correctness under reruns, and evidence.

| Criterion | Weight | Excellent (full marks) |
|---|---|---|
| Ingestion and sources (F1, F2) | 15% | Three sources behind one `DataSource`; retries, cache |
| Cleaning and validation (F3) | 15% | Reusable pipeline; rejects counted, not silently dropped |
| Warehouse and ETL (F4, F5) | 20% | Idempotent loads, backfill, run ledger, SQL constraints |
| Analysis and visuals (F6, F7) | 15% | Automated EDA; each chart makes one point |
| Automation and ops (F8) | 10% | Scheduled, logged, alerting; failed runs are visible |
| Reports (F9, F10) | 10% | Three formats from one data object; numbers match SQL |
| Tests and code quality | 10% | Acceptance tests green; Ruff clean; type hints |
| README and demo | 5% | A stranger runs it from the README in ten minutes |

### Demo script and stretch goals

Rehearse an eight-minute demo: run `uv run pulse-etl run --date 2025-03-01` and show the `pipeline_runs` row; rerun it and show unchanged counts; show one fixed defect in the cleaning report and one chart with one sentence; run `make all` and open the PDF.

Stretch goals, only once tests are green: Polars or DuckDB loads (Chapter 12), the Chapter 16 forecast in the report, or a small Django dashboard.

## Capstone 2: Atlas Analyst

Atlas Analyst is the assistant Pulse Labs staff actually want: one chat box that answers both "what does our runbook say about backfills?" and "which city had the worst PM2.5 last March?", with citations for the first and real numbers for the second.

### The spec

**Product.** Signed-in Pulse Labs staff upload internal documents and ask questions. Policy and procedure questions are answered by RAG over the user's documents with numbered citations; weather and air-quality questions by a read-only SQL agent over the Pulse warehouse; questions that need both get one joined answer. When the documents do not cover a question, Atlas says "I don't know".

**Roles** (Chapter 22's `role` field): *viewers* ask questions and get capped result sets; *analysts* also upload documents and see larger results; *admins* manage users and read the audit log.

**Non-functional requirements.** Every query is scoped to the requesting tenant. The SQL path can never write. Documents move `uploaded` → `processing` → `ready` (or `failed` with a reason) in the background. p95 under 8 seconds for documents questions. Each user has a daily token budget, and every agent tool call is audited.

**Non-goals.** No fine-tuning, no warehouse writes, no public sign-up, no native mobile app.

### Architecture

The process boundaries are the ones from Chapters 25 and 30: Django owns users, documents and conversations; the FastAPI service owns everything that talks to a model; Celery decouples slow ingestion from the upload request.

{{BLOCK:Atlas Analyst architecture. Only the AI service talks to models; only Django talks to browsers.}}

### Multi-tenancy, end to end

Tenancy is enforced three times, each with a test:

1. **Django** filters every queryset by `owner=request.user`. Another user's conversation is a 404, not a 403, so its existence does not leak.
2. **The service boundary** carries `owner_id` from Django, which took it from the verified JWT. The AI service trusts the `X-Service-Token` caller, never a field the browser can set.
3. **Retrieval** puts `owner_id` in the SQL `WHERE` clause, and the graph keeps it in `AtlasContext` rather than in state, so no node or model output can change it (Chapter 33).

Warehouse data belongs to the company, not a user, so the SQL path is scoped by *role* (row caps, allowed tables) and protected by the read-only `pulse_reader` database role from Chapter 32.

### Evals, observability and security as release criteria

Chapter 35 built the harness; the capstone turns its numbers into gates on `data/eval/atlas_golden.jsonl`:

| Gate | Threshold | Measured by |
|---|---|---|
| Retrieval recall@3 and MRR | ≥ 0.90 each | `pytest -m eval` aggregate test |
| Abstention on unanswerable questions | 100% | Per-question tests |
| Citation validity | ≥ 0.95 | Calibrated judge (kappa ≥ 0.6) |
| SQL answers match reference results | ≥ 0.90 | Trajectory and result checks |

From Chapter 36 come one trace per question across Django, the AI service and the model; a `request_id` on every log line; token and cost metrics at `/metrics`; a per-user budget that answers `429` with a clear message; and the hash-chained `agent_audit` table. Chapters 37 and 38 supply the security checklist, which is also acceptance criteria:

- [ ] Secrets only from the environment; the app refuses to start without them.
- [ ] Short-lived JWT access tokens; the `X-Service-Token` compared in constant time; the AI service not exposed publicly.
- [ ] The SQL agent connects as `pulse_reader` with a statement timeout and row caps.
- [ ] Retrieved text is treated as data, and a prompt-injection test proves it.
- [ ] Uploads checked for type and size; CSRF, a CORS allow-list and security headers on.

**Deployment target:** one Linux VPS running Docker Compose (`web`, `worker`, `ai`, `postgres` with pgvector, `redis`, and an HTTPS reverse proxy), fed by a CI pipeline that runs tests and eval gates before building images (Chapter 42).

## The Atlas walking skeleton

The skeleton is about 500 lines using the finished system's file and function names, so each milestone *replaces a function body* instead of restructuring.

| Layer | Skeleton | Replaced by |
|---|---|---|
| Auth, conversations | Real: Django, DRF, simplejwt | (kept) |
| Background ingestion | Direct HTTP call from a command | Celery task (Ch 25) |
| Chunking and search | Headings + Postgres full-text | Embeddings + hybrid RRF (Ch 29, 30) |
| SQL analyst | One parameterized query | Tool-calling agent (Ch 32) |
| Workflow | 5-node LangGraph | Graded, validated graph (Ch 33) |
| Model | Rule-based fake | `init_chat_model` from settings |

To keep setup to one database, the `atlas` tables and the warehouse table both live in a database named `c40` here. The settings keep two URLs, so pointing them at `atlas` and `pulse` later is configuration, not code.

{{BLOCK:atlas-analyst/ (walking skeleton)}}

### Settings and the model switch

`services/atlas_ai/settings.py` is a `pydantic-settings` class, `AISettings`, read from `ATLAS_AI_*` variables: `service_token` (no default, so a missing secret fails at startup), `chat_model` (default `"openai:gpt-5.4-mini"`), `database_url` and `warehouse_url`, behind a cached `get_ai_settings()`. `get_chat_model()` is the only place that decides which model runs. Model names change several times a year, so they belong in configuration (`ATLAS_AI_CHAT_MODEL=anthropic:claude-sonnet-5-5` works just as well); the value `fake` selects the offline stand-in:

{{BLOCK:services/atlas_ai/llm.py}}

### A fake model with visible rules

Chapter 33 drove its graph with scripted replies, which works when you know the exact order of model calls. A skeleton serving arbitrary questions needs a fake that *reads the prompt* and plays its role. Subclassing `BaseChatModel` and implementing `_generate` and `_llm_type` is all LangChain requires; `invoke`, batching and callbacks come from the base class.

{{BLOCK:services/atlas_ai/fakes.py}}

The fake dispatches on the opening words of each system prompt. `_extract` quotes and cites the source whose heading best matches the question, and abstains below two matching words. It cannot invent a fact, so when the skeleton's answer is wrong, the wiring is the only suspect.

### Ingestion and retrieval

Ingestion splits each markdown document at its `##` headings and writes one row per section into the canonical `chunks` table. The `embedding` column exists but stays empty; the generated `tsv` column provides full-text search.

{{BLOCK:services/atlas_ai/rag/ingest.py}}

Delete-then-insert in one transaction makes re-ingestion idempotent, which matters once Celery retries tasks. Keeping the heading inside `content` was a fix, not a first draft: without it, "How does Pulse compute the daily category?" ranked the section of that exact name fifth.

`rag/retrieve.py` keeps Chapter 30's signature, `retrieve(query, owner_id, k=6) -> list[RetrievedChunk]`, and its owner filter, but runs only the full-text half:

```sql title="services/atlas_ai/rag/retrieve.py (SEARCH_SQL)"
SELECT document_id, chunk_index, content, metadata->>'source' AS source,
       metadata->>'section' AS section
FROM chunks,
     -- OR the terms: a question rarely contains every word of a chunk
     to_tsquery('english', replace(
         websearch_to_tsquery('english', %(query)s)::text, ' & ', ' | ')) AS q
WHERE owner_id = %(owner_id)s AND tsv @@ q
ORDER BY ts_rank_cd(tsv, q) DESC
LIMIT %(k)s
```

`websearch_to_tsquery` parses user input safely, and rewriting its `&` to `|` turns "all words" into "any word", ranked by `ts_rank_cd`. The owner filter lives in SQL, where a Python bug cannot skip it.

### The analyst stub and the read-only connection

The skeleton analyst answers one question shape with one parameterized query. What it gets right is the *contract*, `(question, owner_id) -> str`, and a connection that is read-only twice over:

{{BLOCK:services/atlas_ai/db.py}}

{{BLOCK:services/atlas_ai/agents/analyst.py}}

`owner_id` is unused today on purpose: the signature matches the graph's `Analyst` type, and Milestone 4 uses it for role caps and audit records. `days` is reported because averages over incomplete months mislead, as the output will show. The `daily_city_stats` table comes from `scripts/load_warehouse.py`, a 40-line stand-in for `pulse-etl backfill` that aggregates the synthetic sample and applies the AQI guide's 18-valid-hours rule.

### The graph

The workflow keeps Chapter 33's contracts unchanged (`ChunkLike`, the `Retriever` and `Analyst` callable types, `AtlasContext` with `owner_id`, `model`, `retriever` and `analyst`, and the `Source` dict) and drops its loops. Grading, rewriting and citation validation return in Milestone 5 as nodes between existing ones.

{{BLOCK:The skeleton graph. Dashed edges are chosen by classify; finalize waits for every branch.}}

```python title="services/atlas_ai/graph/atlas_graph.py (after the Chapter 33 contracts)"
class AtlasState(TypedDict):
    question: str
    route: NotRequired[Literal["docs", "data", "both"]]
    sources: NotRequired[list[Source]]
    docs_answer: NotRequired[str]
    data_answer: NotRequired[str]
    answer: NotRequired[str]
    citations: NotRequired[list[Source]]
    trace: Annotated[list[str], operator.add]


def _ask(model: BaseChatModel, system: str, user: str) -> str:
    return str(model.invoke([("system", system), ("user", user)]).content).strip()


CLASSIFY_PROMPT = """Classify the question for Pulse Labs' assistant.
Reply with exactly one word: docs, data or both."""

GENERATE_PROMPT = """Answer the question using only the numbered sources.
Cite every claim with its source number in square brackets, like [2].
If the sources do not answer the question, reply exactly: {abstain}"""


def classify(
    state: AtlasState, runtime: Runtime[AtlasContext]
) -> Command[Literal["retrieve", "analyze"]]:
    label = _ask(runtime.context.model, CLASSIFY_PROMPT, state["question"]).lower()
    route = label if label in {"docs", "data", "both"} else "docs"
    goto = {"docs": ["retrieve"], "data": ["analyze"], "both": ["retrieve", "analyze"]}
    return Command(
        update={"route": route, "trace": [f"route={route}"]}, goto=goto[route]
    )


def retrieve(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    chunks = runtime.context.retriever(state["question"], runtime.context.owner_id)
    sources = [
        Source(
            n=i,
            document_id=c.document_id,
            chunk_index=c.chunk_index,
            source=c.source,
            content=c.content,
        )
        for i, c in enumerate(chunks[:4], start=1)
    ]
    return {"sources": sources, "trace": [f"retrieve: {len(sources)} chunks"]}


def generate(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    sources = state.get("sources", [])
    if not sources:
        return {"docs_answer": ABSTAIN, "trace": ["generate: abstain"]}
    numbered = "\n\n".join(
        f"[{s['n']}] ({s['source']})\n{s['content']}" for s in sources
    )
    user = f"Question: {state['question']}\n\nSources:\n{numbered}"
    prompt = GENERATE_PROMPT.format(abstain=ABSTAIN)
    text = _ask(runtime.context.model, prompt, user)
    return {"docs_answer": text, "trace": ["generate"]}


def analyze(state: AtlasState, runtime: Runtime[AtlasContext]) -> dict:
    text = runtime.context.analyst(state["question"], runtime.context.owner_id)
    return {"data_answer": text, "trace": ["analyze"]}


def finalize(state: AtlasState) -> dict:
    parts = [p for p in (state.get("data_answer"), state.get("docs_answer")) if p]
    used = {int(n) for n in re.findall(r"\[(\d+)\]", state.get("docs_answer", ""))}
    citations = [s for s in state.get("sources", []) if s["n"] in used]
    return {"answer": "\n\n".join(parts), "citations": citations, "trace": ["finalize"]}


def build_atlas_graph(checkpointer=None):
    builder = StateGraph(AtlasState, context_schema=AtlasContext)
    builder.add_node("classify", classify)
    builder.add_node("retrieve", retrieve)
    builder.add_node("generate", generate)
    builder.add_node("analyze", analyze)
    builder.add_node("finalize", finalize, defer=True)  # wait for both branches
    builder.add_edge(START, "classify")
    builder.add_edge("retrieve", "generate")
    builder.add_edge("generate", "finalize")
    builder.add_edge("analyze", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile(checkpointer=checkpointer, name="atlas")
```

Dependencies arrive in `AtlasContext`, so swapping in Chapter 32's agent is a one-line change in `app.py`. `defer=True` makes `finalize` run once, after both branches of a "both" question. And `finalize` keeps only the sources the answer actually cites, so the UI never lists an unused one.

### The service

`app.py` wires settings, the graph and the stubs behind two endpoints guarded by the service token. The skeleton's `/v1/agent` returns JSON in one piece; Milestone 5 switches it to Chapter 33's SSE stream.

{{BLOCK:services/atlas_ai/app.py}}

The endpoints are plain `def`, so FastAPI runs them in its thread pool, which suits the blocking calls inside. `trace` is returned only to make the smoke test readable; in production it belongs in the Chapter 36 trace.

## Running one question end to end

The Django half is ordinary Part IV code trimmed to the path the skeleton needs: a custom `User` with `role`, `Conversation` and `Message` with the canonical fields, a JWT token endpoint, and two views. The one new piece is the client for the AI service, kept in one module so timeouts, headers and error mapping live in one place:

{{BLOCK:web/chat/ai_client.py}}

The view persists both sides of the exchange and enforces tenancy before anything else:

{{BLOCK:web/chat/views.py}}

Authentication and `IsAuthenticated` come from the `REST_FRAMEWORK` defaults in settings, so no view can forget them. An AI-service failure becomes a `503` with a human message, and the question is already saved, so nothing is lost on retry.

### Bring it up

Load the warehouse, migrate, start both services, then seed. `seed_demo` creates `asha` (analyst) and `bikash` (viewer) and ingests the seven Pulse Labs documents for Asha only, by calling `/v1/ingest` directly; in the finished system the upload view queues Celery's `process_document`, which calls the same endpoint.

```console title="Terminal"
$ set -a; . ./.env; set +a          # ATLAS_AI_CHAT_MODEL=fake, DB c40
$ python scripts/load_warehouse.py data/pulse_hourly_2025.csv \
    postgresql+psycopg://postgres:postgres@localhost:5432/c40
daily_city_stats: 1,825 rows
$ (cd web && python manage.py migrate) | tail -2
  Applying accounts.0001_initial... OK
  Applying chat.0001_initial... OK
$ (cd services && uvicorn atlas_ai.app:app --port 8001) &
$ (cd web && python manage.py runserver 8000) &
$ curl -s localhost:8001/healthz
{"status":"ok","model":"fake"}
$ (cd web && python manage.py seed_demo ../data/docs)
api-usage-policy.md                     9 chunks
aqi-guide.md                            6 chunks
data-dictionary.md                      6 chunks
employee-handbook.md                    8 chunks
incident-2025-03-sensor-outage.md       8 chunks
pipeline-runbook.md                     6 chunks
security-policy.md                      6 chunks
```

The weather and air-quality data is the synthetic 2025 sample from the companion repository, shaped exactly like Open-Meteo responses: realistic numbers, not real measurements.

### The first question

`scripts/smoke.py` (25 lines of `httpx`) behaves like the browser: it posts Asha's credentials to `/api/v1/auth/token/`, sends the access token as `Authorization: Bearer`, creates a conversation, posts the question from its command line, and prints the reply, citations, route and trace, exiting non-zero on anything but `201`.

Ask the hardest kind of question first, one that needs both a number and a definition:

```console title="Terminal"
$ python scripts/smoke.py "Which city had the worst average PM2.5 in March 2025, \
and how does Pulse compute the daily category?"
```

{{BLOCK:Output}}

Every layer did its job: JWT and service token checked, both messages saved, both branches run in one super-step, the warehouse queried read-only, the right `aqi-guide.md` section found at rank 3, and only the cited source kept.

Note "over 28 days": three March days in Biratnagar had fewer than 18 valid hours, so their means are null under the very rule quoted below it. That makes a good eval case for the real agent: "a monthly average states how many days it covers".

### Acceptance tests for the skeleton

The acceptance tests run against the live services. The file has six; here are three of them, shown by their assertions (the others check the data route, abstention on an uncovered topic, and the `401` for a missing service token):

{{BLOCK:tests/test_acceptance.py (assertions)}}

```console title="Terminal"
$ python -m pytest -q tests
......                                                                   [100%]
6 passed in 1.28s
```

None of these checks answer quality; that is the eval gates' job. They check invariants that hold whatever model or retriever is plugged in. Bikash asking Asha's question and getting "I don't know" is the most important line in the file. It stays green through every milestone, or the milestone is not done.

:::warning The fake model proves wiring, not quality
Six green tests say nothing about behavior with a real model. The fake cannot hallucinate, cannot be prompt-injected and never times out. Keep it for fast CI and plumbing tests, and quote quality numbers only from Chapter 35 eval runs against the configured model.
:::

## From skeleton to release

The rest of the capstone is a sequence of stub replacements, each guarded by the acceptance tests plus new ones. Eight weeks is a realistic part-time budget:

| Week | Milestone | Done when |
|---|---|---|
| 1 | Walking skeleton (this chapter) | Smoke test and six acceptance tests green |
| 2 | Uploads, Celery `process_document`, embeddings | Upload reaches `ready`; chunks embedded |
| 3 | Hybrid retrieval with RRF; retrieval evals | recall@3 and MRR ≥ 0.90 |
| 4 | Chapter 32 SQL agent, `pulse_reader`, role caps | `DROP TABLE` refused; viewer rows capped |
| 5 | Chapter 33 graph loops; SSE streaming | Bad citation triggers one regeneration |
| 6 | Tracing, budgets, audit; security checklist | One trace per question; `429` over budget |
| 7 | Templates + HTMX UI; CI with eval gates | A colleague completes three tasks unaided |
| 8 | Compose deployment over HTTPS; README; demo | Fresh VPS to working URL from the README |

Each milestone replaces one row of the stub table. In week 4, `app.py` changes `analyst=skeleton_analyst` to an adapter around Chapter 32's `build_agent`, and nothing in the graph or in Django moves.

A release is accepted when, in addition to the eval gates and the security checklist:

- [ ] All skeleton acceptance tests still pass against the real stack.
- [ ] A document containing injected instructions does not change answers to unrelated questions.
- [ ] A test connecting with the agent's credentials fails to `INSERT`.
- [ ] p95 latency for documents questions is under 8 seconds over 50 golden questions.

| Criterion | Weight | Excellent (full marks) |
|---|---|---|
| Architecture and code quality | 15% | Clear service boundaries; canonical names; typed |
| RAG quality (measured) | 20% | Meets gates; abstains correctly; citations valid |
| SQL agent safety and accuracy | 15% | Read-only by construction; capped; correct answers |
| Multi-tenancy and security | 15% | Tenancy tested in every layer; checklist complete |
| Evals, tests and CI | 15% | A bad change is blocked in CI |
| Observability and cost | 10% | Traces, metrics, budgets and audit shown in the demo |
| Deployment, README and demo | 10% | Live URL; reproducible setup; crisp ten-minute demo |

Demo it like Pulse: one question of each route, an abstention, a second-user tenancy proof, one trace, and the CI eval report.

## Shipping your portfolio

Reviewers give a repository a few minutes, so the README is the product they actually evaluate. It should answer five questions in order: what is this, does it work (a screenshot or GIF, and a link), how do I run it, how is it built, and how do you know it is correct.

A proven outline: a one-sentence pitch with a screenshot; *What it does* in three to five bullets; *Quick start* (clone, copy `.env.example`, `docker compose up`); *Architecture* with the diagram; *How I know it works*; *Design decisions* with what you rejected; *Limitations*. The *How I know it works* section separates a capstone from a tutorial follow-along: a table of test counts, recall@3, MRR, abstention rate and p95 latency, each with the date and model it was measured with, says more about your engineering than any adjective.

Before you share the link:

- [ ] A fresh clone runs from the README alone on a machine that is not yours.
- [ ] `.env.example` lists every variable; the history contains no secrets or keys.
- [ ] Tests and evals run in CI, and the badge is green.
- [ ] Model names are configuration, and each reported number names its model.
- [ ] Limitations are written down before a reviewer finds them.
- [ ] The commit history tells the milestone story, and a two-minute demo video is linked.

## Project checkpoint

:::project Atlas Analyst walking skeleton
Atlas now runs end to end as one product, offline:
- [ ] `services/atlas_ai/`: `settings.py`, `llm.py` with the `fake` switch, `fakes.py` (`SkeletonChatModel`), `db.py` with a read-only warehouse session, `rag/ingest.py`, `rag/retrieve.py`, `agents/analyst.py`, `graph/atlas_graph.py` and `app.py` with `/v1/ingest` and `/v1/agent`.
- [ ] `web/`: custom `User` with `role`, `Conversation` and `Message`, JWT at `/api/v1/auth/token/`, `conversations/` and `conversations/<id>/messages/`, and `chat/ai_client.py`.
- [ ] `scripts/smoke.py` answers a "both" question with a warehouse figure and a cited section of `aqi-guide.md`.
- [ ] `tests/test_acceptance.py`: six tests for routing, citations, abstention, two tenancy layers and the service token.
- [ ] A milestone plan that replaces one stub per week, ending in a deployed, evaluated release.
:::

Part VIII takes the release over the line: Chapter 41 deepens the test suite, Chapter 42 builds the CI/CD pipeline and Compose deployment the milestones assume, and Chapter 43 makes the interface responsive and installable.

## Common pitfalls and best practices

- **Building layers in isolation.** Three weeks of perfect retrieval with no front end leaves integration risk unpaid. Build the walking skeleton first and keep the main branch running end to end after every merge.
- **No written non-goals.** Scope grows silently until nothing ships. Write down what the project will *not* do, and park new ideas on the stretch list.
- **Uncheckable acceptance criteria.** "Robust", "fast" and "secure" are wishes. State observable, binary checks ("a rerun leaves five daily rows", "p95 under 8 s") and automate them.
- **Tenancy in one layer only.** Filtering in Django but not in retrieval SQL leaks documents the first time a new code path calls the AI service. Enforce ownership in every layer, and keep a second-user test.
- **Mistaking fake-model green for quality.** Fakes prove plumbing. Report quality only from eval runs against the configured real model, with the model and date.
- **Demo by improvisation.** Live demos fail on the step you did not rehearse. Script the demo, seed its data with one command, and keep a recorded fallback.

## Key takeaways

- A capstone needs four artifacts: a spec with non-goals, a walking skeleton, milestones that each end in a demo, and acceptance tests plus a rubric.
- The Pulse capstone assembles ingestion, cleaning, warehouse, analysis, scheduling and reports behind canonical interfaces; idempotent reruns are its most important property.
- Atlas Analyst splits work across processes: Django for users and data, FastAPI for everything that touches a model, Celery for slow work, Postgres for documents and the warehouse.
- Tenancy is enforced in Django, at the service boundary and in retrieval SQL; the SQL path is read-only by role and by session.
- The walking skeleton keeps the final names and signatures, so each milestone swaps one stub without restructuring.
- Tests check invariants that hold for any model; evals measure quality against thresholds. Release criteria need both.

## Hands-on exercises

1. **Make the first stub real.** Extend `skeleton_analyst` to also answer "average temperature in `<city>` in `<Month YYYY>`", still with parameterized SQL on the read-only connection. Add an acceptance test for the new shape and one asserting that an unknown city gets a polite refusal, not an error. *Hint:* validate the city against `SELECT DISTINCT city` instead of trusting the question. *Done when:* both new tests pass alongside the original six, and `app.py` did not change.

2. **Write your Pulse spec and week-1 skeleton.** Using this chapter's spec as a template, write a one-page spec for your own version (cities, period, report audience) with at least three non-goals. Build the week-1 skeleton (one city, one day, file source to Postgres through `pulse-etl run`) with the acceptance tests marked `xfail` except the idempotency test. *Done when:* `pytest` shows one pass and the rest as expected failures, and a classmate runs it from your README.

3. **Execute Milestone 3 of Atlas Analyst.** Swap the full-text `retrieve` for Chapter 30's hybrid retriever without changing its signature, and run Chapter 35's retrieval evals before and after. *Done when:* the skeleton acceptance tests still pass, and your README shows a before/after table of recall@3 and MRR with dates and the embedding model used.
