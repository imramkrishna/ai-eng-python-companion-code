::: chapter 40 | Capstone | Capstone Projects | Two complete projects written as professional specs, with milestones, acceptance tests and rubrics, and a working Atlas Analyst skeleton that answers its first question end to end.

Every chapter so far has handed you a finished module. Real projects do not arrive that way. They arrive as a paragraph from a manager ("can we get monthly air-quality reports out of the sensor data?") or a line in a course outline ("mini project: full pipeline"), and the first hard problem is not code. It is deciding what "done" means, in what order to build things, and how to prove to someone else that the result works.

This chapter gives you two capstones, written the way a tech lead would hand them to a team. The first is **Pulse**, the applied data pipeline from Parts II and III, packaged as the ENCT 325 mini project: ingestion, cleaning, a warehouse, analysis, charts, scheduling and automated reports. The second is **Atlas Analyst**, the full-stack AI assistant from Parts IV to VI: Django, DRF, a FastAPI AI service, Celery, Postgres with pgvector, RAG over Pulse Labs documents and a read-only SQL agent over the Pulse warehouse, evaluated, observed and deployed.

Each capstone has a spec, an architecture, milestones, acceptance tests and a grading rubric. For Atlas Analyst you also get something more useful than advice: a running *walking skeleton*. It wires every layer together with the simplest possible stand-ins and a fake model, so one real question travels from a JWT-authenticated request through Django, the AI service, a LangGraph workflow, full-text retrieval and a warehouse query, and back. You start the capstone from something that works and replace one stub at a time.

:::syllabus
ENCT 325 — 5.6 and 6.7 Case studies · Tutorial 12 Mini case study · Practical 8 Mini project (full pipeline)
Web Technology — 6.1 Full-stack development · 6.2 Testing and QA · 6.3 DevOps and CI/CD
:::

## What you will learn

- Turn a vague project request into a spec with scope, non-goals, acceptance tests and a rubric.
- Plan the Pulse data pipeline capstone as week-by-week milestones, each ending in a demonstrable result.
- Design Atlas Analyst as a multi-tenant, evaluated and observable full-stack AI product.
- Build and run a walking skeleton that pushes one question through every layer offline.
- Package either project as a portfolio piece with a README a reviewer can run in ten minutes.

## How to run a capstone

A capstone fails in one of two ways. Either it never converges, because every layer is being perfected in isolation and nothing connects until the last week, or it converges on the wrong thing, because nobody wrote down what "working" means. Four artifacts prevent both failures, and you will write all four for each project.

The **spec** says what the system does, for whom, and what it deliberately does not do. Non-goals matter as much as goals: "no user-facing dashboard" is a decision that saves two weeks. The **walking skeleton** is the thinnest possible version of the whole system that runs end to end: every component exists, most of them are stubs, and data flows through all of them. Alistair Cockburn coined the term; the idea is that integration risk is the biggest risk, so you retire it first. **Milestones** grow the skeleton one layer at a time, and each ends with something you can demonstrate, not "70% of the ETL". **Acceptance tests and a rubric** turn "done" into checks a reviewer can run without trusting your word.

```dot caption="The capstone loop: integrate first, then deepen one layer per milestone." maxh="60mm"
  rankdir=LR;
  spec [label="spec +\nnon-goals", @human];
  skel [label="walking\nskeleton", @tool];
  ms [label="milestone:\nreplace a stub", @tool];
  acc [label="acceptance\ntests", @decision];
  demo [label="demo +\nREADME", @io];
  spec -> skel -> ms -> acc;
  acc -> ms [label="next stub", style=dashed];
  acc -> demo [label="all green"];
```

The loop has one rule that is easy to state and hard to follow: **the main branch always runs end to end**. A milestone that breaks the smoke test is not finished, even if the new component is beautiful in isolation. This is the same discipline as Chapter 35's eval gates, applied to the whole project.

:::tsmap Walking skeletons in TypeScript terms
If you have run `create-next-app`, added one API route that reads one row from Postgres, and deployed it to Vercel before writing any real feature, you have built a walking skeleton. The Python version below is the same idea across more processes: Django plays the Next.js app, FastAPI plays an internal service, and a fake model stands in for the provider SDK, the way you would mock `fetch` in a Jest test.
:::

### Writing acceptance criteria that survive review

A good acceptance criterion is observable from outside the code, binary, and cheap to check. "The cleaning pipeline is robust" fails all three. "Running `pulse-etl run --date 2025-03-01` twice leaves exactly 120 rows in `readings` for that day" passes all three. Write criteria in the language of the user or operator, then automate as many as you can as tests. The ones you cannot automate (a chart is readable, a demo flows) go in the rubric, judged by a person.

For AI features, split criteria into two kinds, as Chapter 35 taught. *Tests* are contracts that always pass: a user never sees another tenant's documents, the SQL tool rejects `DROP TABLE`. *Evals* are measurements with thresholds: recall@3 of at least 0.90 on the golden set. Mixing them up produces either flaky tests or untested invariants.

## Capstone 1: the Pulse applied data pipeline

This is the ENCT 325 mini project (Practical 8): a complete, automated data pipeline with analysis and reporting. You have built every piece of it in Chapters 3 to 19; the capstone is about assembling them into one product that runs unattended and proves its own correctness.

### The spec

**Product.** Pulse collects hourly weather and air-quality data for five Nepali cities (Kathmandu, Pokhara, Biratnagar, Bharatpur, Dharan), cleans and stores it, analyzes it, and publishes a monthly air-quality report as Excel, HTML and PDF without anyone pressing a button.

**Users.** An analyst who reads the monthly report and explores the warehouse; an operator who is paged when a run fails.

**Data sources.** The Open-Meteo forecast/archive API for `temperature_2m`, `relative_humidity_2m`, `precipitation` and `wind_speed_10m`, and the Open-Meteo air-quality API for `pm2_5` and `pm10`, both requested with `timezone=Asia/Kathmandu`. The API is free and needs no key. The companion repository ships a synthetic sample shaped exactly like the real responses, so the project also runs offline. A third source is scraped: the bilingual air-quality bulletin from Chapter 9, parsed with BeautifulSoup. A fourth is the messy legacy CSV export from Chapter 11.

**Required features**, each mapped to the chapter where you built it:

| # | Feature | Built in |
|---|---|---|
| F1 | API ingestion with timeouts, retries, caching | Ch 9, 18 |
| F2 | Scraped bulletin and legacy CSV as extra `DataSource`s | Ch 4, 9, 11 |
| F3 | Reusable `CleaningPipeline` with a per-step report | Ch 11 |
| F4 | Postgres warehouse: `readings`, `daily_city_stats`, `pipeline_runs` | Ch 8, 17 |
| F5 | Idempotent `run_pipeline(run_date)` and `pulse-etl` CLI | Ch 17 |
| F6 | Automated EDA report and statistics | Ch 13, 14 |
| F7 | Static and interactive charts plus a dashboard | Ch 15 |
| F8 | Scheduler with retries, alerting and logs | Ch 18 |
| F9 | Monthly Excel/HTML/PDF report via `build_report` | Ch 19 |
| F10 | Optional: model-written narrative that cannot invent numbers | Ch 28 |

**Non-goals.** No web front end, no real-time streaming, no multi-user access control. The warehouse is a single Postgres database. These are good stretch goals precisely because the core does not depend on them.

### Architecture

The pipeline is a chain of small, separately testable stages around one database. Arrows are data, not control: the scheduler only calls `run_pipeline` and `build_report`.

```dot caption="Pulse capstone architecture. Every stage reads and writes through the warehouse or the lake." maxh="105mm"
  rankdir=TB;
  api [label="Open-Meteo\nAPIs", @io];
  scrape [label="bulletin\nscraper", @io];
  legacy [label="legacy\nCSV", @io];
  extract [label="extract\n(DataSource)", @tool];
  lake [label="raw lake\n(JSON/Parquet)", @data];
  clean [label="CleaningPipeline\n+ validate", @tool];
  wh [label="Postgres warehouse\nreadings, daily_city_stats\npipeline_runs", @data];
  eda [label="EDA +\ncharts", @tool];
  report [label="build_report\nxlsx/html/pdf", @tool];
  llm [label="narrative\n(optional)", @llm];
  sched [label="cron / systemd\nscheduler", @infra];
  ops [label="operator\nalerts", @human];
  api -> extract; scrape -> extract; legacy -> extract;
  extract -> lake -> clean -> wh;
  wh -> eda; wh -> report; llm -> report [style=dashed];
  sched -> extract [style=dashed, label="daily"];
  sched -> report [style=dashed, label="monthly"];
  sched -> ops [style=dashed, label="on failure"];
```

### Repository layout

Keep the canonical names from earlier chapters. A grader who has read this book should find `run_pipeline` in `etl.py`, not in `main2.py`.

```text title="pulse/ (capstone repository)"
pulse/
├── pyproject.toml          # uv project; [project.scripts] pulse-etl = "pulse.etl:main"
├── README.md
├── Makefile                # make all: ingest, test, report, archive (Ch 19)
├── .env.example            # DATABASE_URL, DATA_DIR; never the real .env
├── data/
│   ├── raw/openmeteo/      # API responses or the synthetic sample
│   └── lake/               # raw and staged partitions (Ch 17)
├── src/pulse/
│   ├── config.py  logging_config.py  models.py  aqi.py
│   ├── sources.py  scrape.py  ingest.py  http_client.py
│   ├── clean.py  features.py  db.py  lake.py  etl.py
│   ├── stats.py  eda.py  viz.py  ml.py
│   ├── scheduler.py  reliability.py
│   ├── report_data.py  report_excel.py  report_html.py  report.py
│   └── templates/
├── tests/                  # unit tests per module + tests/test_acceptance.py
├── notebooks/              # exploration only; nothing imports from here
└── reports/                # generated output, git-ignored
```

The `notebooks/` rule deserves emphasis. Notebooks are where you discover what to build; modules are where it lives. If a chart in the final report exists only in a notebook cell, it is not automated, and F9 fails.

## Building Pulse in milestones

Six weeks is a realistic budget for a student working part-time, and it maps onto a semester project. Each milestone ends with a demo you could give in two minutes.

| Week | Milestone | Demo at the end |
|---|---|---|
| 1 | Skeleton: one city, one day, file source to Postgres; `pulse-etl run` | Row counts in `readings` |
| 2 | All sources (API, scraper, legacy CSV); cleaning pipeline with report | Per-step cleaning report |
| 3 | Warehouse complete: daily stats, run ledger, backfill, validation | Backfill of 2025, ledger query |
| 4 | EDA report, statistics, charts and a dashboard | EDA HTML and a figure set |
| 5 | Scheduler, retries, alerts; `build_report` for one month | Excel, HTML and PDF on disk |
| 6 | Acceptance tests, README, demo rehearsal, one stretch goal | The full demo script |

Week 1 is the walking skeleton for Pulse: `OpenMeteoFileSource` for Kathmandu, `transform` with an empty cleaning pipeline, `load` into `readings`, run from the CLI. It looks trivial, and it surfaces every configuration problem (database URL, time zones, package imports) in the first week instead of the last.

### Acceptance tests

These tests describe the finished product from the outside. Write them in week 1, mark them `xfail` until their milestone lands, and watch them turn green. They use only the public names from Chapters 3, 11, 17 and 19, so they double as a check that you kept the canonical API.

```python title="tests/test_acceptance.py"
"""Pulse capstone acceptance tests: the product, seen from outside."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import Engine, text

from pulse.aqi import pm25_category
from pulse.db import make_engine
from pulse.etl import run_pipeline
from pulse.report import build_report

DAY = date(2025, 3, 1)


@pytest.fixture(scope="module")
def engine() -> Engine:
    # A dedicated test database, created and migrated by the Makefile.
    return make_engine("postgresql+psycopg://postgres:postgres@localhost/pulse_test")


def count(engine: Engine, sql: str, **params: object) -> int:
    with engine.connect() as conn:
        return conn.execute(text(sql), params).scalar_one()


def test_one_day_loads_every_city_and_hour(engine: Engine) -> None:
    stats = run_pipeline(DAY, engine=engine)
    assert stats.status == "success"
    n = count(engine, "SELECT count(*) FROM readings WHERE time::date = :d", d=DAY)
    assert n == 5 * 24


def test_rerunning_a_day_is_idempotent(engine: Engine) -> None:
    run_pipeline(DAY, engine=engine)
    run_pipeline(DAY, engine=engine)
    n = count(engine, "SELECT count(*) FROM daily_city_stats WHERE date = :d", d=DAY)
    assert n == 5


def test_every_run_is_in_the_ledger(engine: Engine) -> None:
    before = count(engine, "SELECT count(*) FROM pipeline_runs")
    run_pipeline(DAY, engine=engine)
    assert count(engine, "SELECT count(*) FROM pipeline_runs") == before + 1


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
    sheet = pd.read_excel(files["xlsx"], sheet_name=None)
    assert len(sheet) >= 2  # summary plus at least one data sheet
```

Each test pins a property a user cares about. The idempotency test is the most valuable one: scheduled jobs *will* be rerun, by a retry, by a confused operator, by a catch-up after downtime, and a pipeline that double-counts on rerun corrupts every report downstream. The breakpoint test pins the boundary values, which is where off-by-0.1 bugs live.

:::tip Test against a throwaway database
Point acceptance tests at a database such as `pulse_test`, created fresh by `make test`, never at the warehouse you demo from. The fastest way to lose a week of backfilled data is a test fixture that runs `TRUNCATE` against the wrong URL.
:::

### Grading rubric

The rubric weights what distinguishes engineering from scripting: automation, correctness under reruns, and evidence. Use it to grade yourself before anyone else does.

| Criterion | Weight | Excellent (full marks) |
|---|---|---|
| Ingestion and sources (F1, F2) | 15% | Three sources behind one `DataSource` interface; retries and cache |
| Cleaning and validation (F3) | 15% | Reusable pipeline, per-step report, rejects counted not dropped |
| Warehouse and ETL (F4, F5) | 20% | Idempotent loads, backfill, run ledger, constraints in SQL |
| Analysis and visuals (F6, F7) | 15% | Automated EDA; charts that make one point each |
| Automation and ops (F8) | 10% | Scheduled, logged, alerting; a failed run is visible |
| Reports (F9, F10) | 10% | Three formats from one data object; numbers match SQL |
| Tests and code quality | 10% | Acceptance tests green; Ruff clean; type hints |
| README and demo | 5% | A stranger runs it from the README in ten minutes |

### Demo script

A demo is a performance with a script, not a tour of your editor. Rehearse this sequence until it takes under eight minutes:

1. **The problem** (30 seconds): five cities, hourly data, gaps, and a monthly report nobody wants to make by hand.
2. **A clean run**: `uv run pulse-etl run --date 2025-03-01`, then query `pipeline_runs` to show the ledger row.
3. **Resilience**: run the same date again and show the row counts did not change; then show a logged retry from a simulated API failure.
4. **Data quality**: open the cleaning report and point at one real defect it fixed (the `-999` sentinel, the `"ERR"` strings).
5. **Insight**: one chart with one sentence, such as the winter PM2.5 peak in Kathmandu.
6. **The product**: run `make all` and open the PDF it produced.
7. **Close**: what you would build next, from the stretch goals.

### Stretch goals

Pick at most one or two, and only after the acceptance tests are green: switch the warehouse loads to Polars or DuckDB and measure the speedup (Chapter 12); add the PM2.5 forecast from Chapter 16 to the report; schedule with APScheduler and a persistent job store; publish the dashboard as a small Django page, which is a gentle bridge to the second capstone.

## Capstone 2: Atlas Analyst

Atlas Analyst is the assistant Pulse Labs staff actually want: one chat box that answers both "what does our runbook say about backfills?" and "which city had the worst PM2.5 last March?", with citations for the first and real numbers for the second.

### The spec

**Product.** A web application where signed-in Pulse Labs staff upload internal documents and ask questions. Questions about policies and procedures are answered by RAG over the user's documents, with numbered citations. Questions about weather and air quality are answered by a read-only SQL agent over the Pulse warehouse. Questions that need both get both, joined into one answer.

**Users and roles.** The canonical `role` field from Chapter 22: *viewers* ask questions and get capped result sets; *analysts* also upload documents and see larger query results; *admins* manage users and see the audit log.

**Functional requirements.**

- Upload a document; it is processed in the background and moves `uploaded` → `processing` → `ready` (or `failed` with a reason).
- Ask a question in a conversation; the answer streams, and cited sources are listed and clickable.
- Data answers show the figures and, on request, the SQL that produced them.
- The assistant says "I don't know" rather than guessing when the documents do not cover a question.

**Non-functional requirements.** Every query is scoped to the requesting tenant. The SQL path can never write. p95 latency for a documents answer is under 8 seconds. Each user has a daily token budget. Every agent tool call is audited.

**Non-goals.** No fine-tuning, no write actions in the warehouse, no public sign-up, no mobile app (the PWA work in Chapter 43 is a stretch goal).

### Architecture

The system keeps the process boundaries established in Chapters 25 and 30: Django owns users, documents and conversations; the FastAPI service owns everything that talks to a model; Celery decouples slow ingestion from the upload request.

```dot caption="Atlas Analyst architecture. Only the AI service talks to models; only Django talks to browsers." maxh="110mm"
  rankdir=TB;
  user [label="browser\n(Django templates + HTMX)", @human];
  web [label="Django + DRF\n/api/v1, JWT", @tool];
  worker [label="Celery worker\nprocess_document", @tool];
  redis [label="Redis\nbroker", @infra];
  ai [label="FastAPI atlas_ai\n/v1/ingest /v1/ask /v1/agent", @tool];
  graph [label="LangGraph\natlas_graph", @tool];
  model [label="chat model +\nembeddings", @llm];
  atlas [label="Postgres atlas\nDjango tables + chunks\n(pgvector, tsvector)", @data];
  pulse [label="Postgres pulse\nwarehouse\n(pulse_reader)", @data];
  user -> web;
  web -> redis -> worker;
  web -> ai [label="X-Service-Token"];
  worker -> ai [label="ingest"];
  ai -> graph -> model;
  graph -> atlas [label="retrieve"];
  graph -> pulse [label="SELECT only"];
  web -> atlas;
```

### Multi-tenancy, end to end

Tenancy is the requirement most often implemented in one layer and forgotten in the next. In Atlas Analyst it is enforced in three places, and each has a test:

1. **Django** filters every queryset by `owner=request.user`. Another user's conversation is a 404, not a 403, so its existence is not leaked.
2. **The service boundary** carries `owner_id` from Django, which took it from the verified JWT. The AI service trusts the `X-Service-Token` caller, never a field the browser can set.
3. **Retrieval** puts `owner_id` in the SQL `WHERE` clause, inside the database, and the graph keeps `owner_id` in its `AtlasContext` rather than its state, so no node and no model output can change it (Chapter 33).

The warehouse is different: Pulse data belongs to the company, not to a user, so the SQL path is scoped by *role* (row caps, allowed tables) instead of by owner, and protected by the read-only `pulse_reader` database role from Chapter 32.

### Quality: evals as release criteria

Chapter 35 built the harness; the capstone turns its numbers into gates. A release candidate ships only if all of these hold on `data/eval/atlas_golden.jsonl`:

| Gate | Threshold | Measured by |
|---|---|---|
| Retrieval recall@3 | ≥ 0.90 | `pytest -m eval` aggregate test |
| Retrieval MRR | ≥ 0.90 | same |
| Abstention on unanswerable questions | 100% | per-question tests |
| Citation validity (cited source exists, supports claim) | ≥ 0.95 | calibrated judge, kappa ≥ 0.6 |
| SQL answers match reference query results | ≥ 0.90 | trajectory and result checks |

The abstention gate is 100% on purpose. A system that answers a salary question from the employee handbook by guessing is worse than one that refuses, and a single such failure in a demo erodes all trust.

### Observability, cost and security

From Chapter 36, the capstone requires: one trace per question spanning Django, the AI service and the model call; `request_id` on every log line in all three processes; token and cost metrics by feature at `/metrics`; a per-user budget that returns `429` with a clear message; and the hash-chained `agent_audit` table written by every tool call.

The security checklist combines Chapters 37 and 38. Treat it as acceptance criteria, not advice:

- [ ] Secrets only from environment variables; the app refuses to start without them.
- [ ] Short-lived JWT access tokens; refresh tokens rotated and blacklisted on logout.
- [ ] `X-Service-Token` compared in constant time; the AI service is not exposed publicly.
- [ ] The SQL agent connects as `pulse_reader` (SELECT only) with a statement timeout and row caps.
- [ ] Retrieved text is treated as data: the system prompt says so, and an injection test proves it.
- [ ] Uploads checked for type and size; served with `Content-Disposition: attachment`.
- [ ] CSRF on session-authenticated pages, a CORS allow-list on the API, security headers on.
- [ ] Rate limits and token budgets per user; audit log verified daily.

### Deployment target

The target is deliberately modest: one Linux VPS running Docker Compose with six services (`web`, `worker`, `ai`, `postgres` with pgvector, `redis`, and a reverse proxy terminating HTTPS), plus a CI pipeline that runs unit tests, acceptance tests and the eval gates before building images. Chapter 42 covers the pipeline and the Compose file. A single well-run VPS is a stronger portfolio piece than a half-configured Kubernetes cluster, and it is how many real internal tools are hosted.

## The Atlas walking skeleton

The spec above is large. The skeleton is small on purpose: about 500 lines across the same files and names the finished system uses, so that every later milestone *replaces* a function body instead of restructuring the project. Here is what it stubs and what is real:

| Layer | Skeleton | Replaced by |
|---|---|---|
| Auth, conversations | Real: Django, DRF, simplejwt | (kept) |
| Background ingestion | Direct HTTP call from a command | Celery task (Ch 25) |
| Chunking and search | Headings + Postgres full-text | Embeddings + hybrid RRF (Ch 29, 30) |
| SQL analyst | One parameterized query | Tool-calling agent (Ch 32) |
| Workflow | 5-node LangGraph | Graded, validated graph (Ch 33) |
| Model | Rule-based fake | `init_chat_model` from settings |

The skeleton lives in `atlas-analyst/`, with the sample data from the companion repository linked in as `data/`. To keep setup to one database, both the `atlas` tables and the warehouse table live in a database named `c40` here; the settings keep two separate URLs, so pointing them at `atlas` and `pulse` later is a configuration change, not a code change.

```text title="atlas-analyst/ (walking skeleton)"
atlas-analyst/
├── .env                      # dev-only values; .env.example is committed instead
├── data/                     # docs/, pulse_hourly_2025.csv, eval/
├── scripts/
│   ├── load_warehouse.py     # stand-in for `pulse-etl backfill`
│   └── smoke.py              # one question through the whole stack
├── services/atlas_ai/
│   ├── settings.py  llm.py  fakes.py  db.py  app.py
│   ├── rag/ingest.py  rag/retrieve.py
│   ├── agents/analyst.py
│   └── graph/atlas_graph.py
├── web/
│   ├── manage.py  atlas_web/settings.py  atlas_web/urls.py
│   ├── accounts/models.py    # User(AbstractUser) with role
│   └── chat/                 # models, views, ai_client, seed_demo command
└── tests/test_acceptance.py
```

### Settings and the model switch

The AI service reads everything from `ATLAS_*` environment variables. The service token has no default, so a missing secret fails at startup, not on the first request:

```python title="services/atlas_ai/settings.py"
"""Settings for the Atlas AI service, read from ATLAS_AI_* environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ATLAS_AI_", env_file=".env")

    service_token: str  # shared secret with Django; no default on purpose
    chat_model: str = "openai:gpt-5.4-mini"  # "fake" runs fully offline
    database_url: str = "postgresql://postgres:postgres@localhost:5432/atlas"
    warehouse_url: str = "postgresql://pulse_reader@localhost:5432/pulse"


@lru_cache
def get_ai_settings() -> AISettings:
    return AISettings()
```

`get_chat_model()` is the only place that decides which model runs. Model names change several times a year, so they belong in configuration (`ATLAS_CHAT_MODEL=anthropic:claude-sonnet-5-5` works just as well); the special value `fake` returns the offline stand-in:

```python title="services/atlas_ai/llm.py"
"""The one place that decides which chat model the service uses."""

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from .fakes import SkeletonChatModel
from .settings import get_ai_settings


def get_chat_model() -> BaseChatModel:
    name = get_ai_settings().chat_model
    if name == "fake":
        return SkeletonChatModel()
    return init_chat_model(name, temperature=0, max_retries=2)
```

### A fake model with visible rules

Chapter 33 drove its graph with scripted replies, which works when you know the exact order of model calls. A skeleton serving arbitrary questions needs something sturdier: a chat model that *reads the prompt* and plays its role with simple rules. Subclassing `BaseChatModel` and implementing `_generate` and `_llm_type` is all LangChain requires; everything else (`invoke`, batching, callbacks) comes from the base class.

```python title="services/atlas_ai/fakes.py"
"""A deterministic stand-in chat model, so the whole stack runs without a key."""

import re
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

DATA_WORDS = {"average", "worst", "highest", "lowest", "mean", "how much", "which city"}
WORD = re.compile(r"[a-z0-9.]+")
SOURCE = re.compile(r"\[(\d+)\] \([^)]*\)\n(.*?)(?=\n\n\[|\Z)", re.S)


def _words(text: str) -> set[str]:
    """Lowercase words longer than three letters, with a crude plural strip."""
    return {w.rstrip("s") for w in WORD.findall(text.lower()) if len(w) > 3}


class SkeletonChatModel(BaseChatModel):
    """Plays the roles in the graph's prompts with simple, visible rules."""

    @property
    def _llm_type(self) -> str:
        return "skeleton-fake"

    def _generate(
        self, messages: list[BaseMessage], stop: Any = None, **kwargs: Any
    ) -> ChatResult:
        system, user = str(messages[0].content), str(messages[-1].content)
        if system.startswith("Classify"):
            text = self._classify(user)
        elif system.startswith("Answer the question"):
            text = self._extract(user)
        else:
            text = "OK"
        return ChatResult(generations=[ChatGeneration(message=AIMessage(text))])

    @staticmethod
    def _classify(question: str) -> str:
        q = question.lower()
        wants_data = any(w in q for w in DATA_WORDS)
        wants_docs = any(w in q for w in ("how does", "policy", "why", "what should"))
        if wants_data and wants_docs:
            return "both"
        return "data" if wants_data else "docs"

    @staticmethod
    def _extract(user: str) -> str:
        """Pick the source whose heading best matches; quote its first two lines."""
        question, _, body = user.partition("\n\nSources:\n")
        wanted = _words(question.removeprefix("Question: "))
        best_n, best_lines, best_score = "", [], 0
        for n, content in SOURCE.findall(body):
            heading, *lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
            score = len(wanted & _words(heading))
            if score > best_score:
                best_n, best_lines, best_score = n, lines, score
        if best_score < 2:
            return "I don't know: the Pulse Labs documents do not cover this."
        quoted = " ".join(
            re.sub(r"^(\d+\.|-)\s+|\*\*", "", ln) for ln in best_lines[:2]
        )
        return f"{quoted} [{best_n}]"
```

The fake dispatches on the first words of the system prompt, so it stays in step with the graph's prompts as long as their openings do not change. `_extract` behaves like a lazy but honest student: it finds the source whose heading shares the most words with the question, quotes it, cites it, and abstains when nothing matches at least two words. It cannot invent a fact, which makes it a good stand-in for testing plumbing and a terrible one for judging answer quality. That is the point: when the skeleton's answers are wrong, the wiring is the only suspect.

### Ingestion and retrieval

Ingestion splits each markdown document at its `##` headings and writes one row per section into the canonical `chunks` table. The `embedding` column exists but stays empty; the generated `tsv` column gives full-text search for free.

```python title="services/atlas_ai/rag/ingest.py"
"""Skeleton ingestion: split markdown by headings, index for full-text search.

Chapter 30's version adds embeddings and change detection; the table is the same.
"""

import re
from pathlib import Path

from psycopg.types.json import Jsonb

from ..db import connect

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS chunks (
    id bigserial PRIMARY KEY,
    document_id int NOT NULL,
    owner_id int NOT NULL,
    chunk_index int NOT NULL,
    content text NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}',
    embedding vector(1536),  -- NULL in the skeleton; Milestone 2 fills it
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    UNIQUE (document_id, chunk_index)
);
CREATE INDEX IF NOT EXISTS chunks_tsv ON chunks USING gin (tsv);
CREATE INDEX IF NOT EXISTS chunks_owner ON chunks (owner_id);
"""


def split_sections(text: str) -> list[tuple[str, str]]:
    """Return (heading, body) pairs for every `##` section."""
    parts = re.split(r"^## +(.+)$", text, flags=re.M)
    return [(h.strip(), b.strip()) for h, b in zip(parts[1::2], parts[2::2])]


def ingest_document(document_id: int, path: Path, owner_id: int) -> int:
    sections = split_sections(Path(path).read_text(encoding="utf-8"))
    with connect() as conn:
        conn.execute(SCHEMA)
        conn.execute("DELETE FROM chunks WHERE document_id = %s", (document_id,))
        for i, (heading, body) in enumerate(sections):
            # Keep the heading in the text: it is often the best search match.
            content = f"{heading}\n\n{body}"
            meta = Jsonb({"source": Path(path).name, "section": heading})
            conn.execute(
                "INSERT INTO chunks (document_id, owner_id, chunk_index, content,"
                " metadata) VALUES (%s, %s, %s, %s, %s)",
                (document_id, owner_id, i, content, meta),
            )
    return len(sections)
```

Delete-then-insert inside one transaction (psycopg's connection context manager commits on success and rolls back on error) makes re-ingesting a document idempotent, which matters as soon as Celery starts retrying tasks. Keeping the heading inside `content` was a fix, not a first draft: without it, the question "How does Pulse compute the daily category?" ranked the section of that exact name fifth, because the words that best describe a section usually *are* its heading.

`retrieve` keeps Chapter 30's signature and owner filter, but searches only the `tsv` column:

```python title="services/atlas_ai/rag/retrieve.py"
"""Skeleton retrieval: full-text only, always filtered by owner.

Chapter 30's hybrid pgvector + full-text RRF version keeps this signature.
"""

from pydantic import BaseModel

from ..db import connect

SEARCH_SQL = """
SELECT document_id, chunk_index, content, metadata->>'source' AS source,
       metadata->>'section' AS section
FROM chunks,
     -- OR the terms: a question rarely contains every word of a chunk
     to_tsquery('english', replace(
         websearch_to_tsquery('english', %(query)s)::text, ' & ', ' | ')) AS q
WHERE owner_id = %(owner_id)s AND tsv @@ q
ORDER BY ts_rank_cd(tsv, q) DESC
LIMIT %(k)s
"""


class RetrievedChunk(BaseModel):
    document_id: int
    chunk_index: int
    content: str
    source: str
    section: str


def retrieve(query: str, owner_id: int, k: int = 6) -> list[RetrievedChunk]:
    params = {"query": query, "owner_id": owner_id, "k": k}
    with connect() as conn:
        rows = conn.execute(SEARCH_SQL, params).fetchall()
    return [
        RetrievedChunk(
            document_id=r[0], chunk_index=r[1], content=r[2], source=r[3], section=r[4]
        )
        for r in rows
    ]
```

`websearch_to_tsquery` parses user input safely (no syntax errors from stray quotes), and rewriting its `&` to `|` turns "all words" into "any word", ranked by `ts_rank_cd`. The query is fully parameterized; the owner filter is in SQL, where a bug in Python cannot skip it.

### The analyst stub and the read-only connection

The skeleton analyst answers exactly one question shape with one parameterized query. What it gets right is the *contract*, `(question, owner_id) -> str`, and the connection, which is read-only twice over:

```python title="services/atlas_ai/db.py"
"""Connections: read-write to the atlas database, read-only to the warehouse."""

import psycopg

from .settings import get_ai_settings


def connect() -> psycopg.Connection:
    return psycopg.connect(get_ai_settings().database_url)


def connect_warehouse() -> psycopg.Connection:
    conn = psycopg.connect(get_ai_settings().warehouse_url)
    # Belt and braces: the pulse_reader role has SELECT only (Chapter 32), and
    # the session refuses writes even if someone points this at a superuser.
    conn.execute("SET default_transaction_read_only = on")
    conn.execute("SET statement_timeout = '5s'")
    conn.commit()
    return conn
```

```python title="services/atlas_ai/agents/analyst.py"
"""Skeleton analyst: one parameterized query instead of Chapter 32's SQL agent.

The contract is what matters here: (question, owner_id) -> answer with figures.
"""

import calendar
import re
from datetime import date

from ..db import connect_warehouse

MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}

WORST_MONTH_SQL = """
SELECT city, round(avg(pm25_mean)::numeric, 1) AS pm25, count(*) AS days
FROM daily_city_stats
WHERE date >= %(start)s AND date < %(end)s AND pm25_mean IS NOT NULL
GROUP BY city
ORDER BY pm25 DESC
"""


def _month(question: str) -> date | None:
    m = re.search(r"\b([a-z]+)\s+(\d{4})\b", question.lower())
    if m and m.group(1) in MONTHS:
        return date(int(m.group(2)), MONTHS[m.group(1)], 1)
    return None


def skeleton_analyst(question: str, owner_id: int) -> str:
    start = _month(question)
    if start is None:
        return "The skeleton analyst only answers 'worst PM2.5 in <Month YYYY>'."
    end = date(start.year + start.month // 12, start.month % 12 + 1, 1)
    with connect_warehouse() as conn:
        rows = conn.execute(WORST_MONTH_SQL, {"start": start, "end": end}).fetchall()
    if not rows:
        return f"The warehouse has no PM2.5 data for {start:%B %Y}."
    city, pm25, days = rows[0]
    runner_up = f" (next: {rows[1][0]}, {rows[1][1]} µg/m³)" if len(rows) > 1 else ""
    return (
        f"{city.title()} had the worst average PM2.5 in {start:%B %Y}: "
        f"{pm25} µg/m³ over {days} days{runner_up}."
    )
```

`owner_id` is unused today, and that is deliberate: the signature matches the `Analyst` type the graph expects, and Milestone 3 uses it to look up the user's role for row caps and to write the audit record. `days` is reported because averages over incomplete months mislead; you will see why in the output. The `daily_city_stats` table itself comes from `scripts/load_warehouse.py`, a 40-line stand-in for `pulse-etl backfill` that aggregates the synthetic sample CSV and applies the 18-valid-hours completeness rule from the AQI guide.

### The graph

The workflow keeps Chapter 33's names (`AtlasContext`, `AtlasState`, `classify`, `retrieve`, `generate`, `analyze`, `finalize`, `build_atlas_graph`) and drops its loops. Grading, query rewriting and citation validation come back in Milestone 4, as new nodes between existing ones.

```dot caption="The skeleton graph. Dashed edges are chosen by classify; finalize waits for every branch." maxh="62mm"
  rankdir=LR;
  q [label="question", @io];
  classify [label="classify", @llm];
  retrieve [label="retrieve", @data];
  generate [label="generate", @llm];
  analyze [label="analyze", @tool];
  finalize [label="finalize\n(deferred)", @tool];
  q -> classify;
  classify -> retrieve [style=dashed];
  classify -> analyze [style=dashed];
  retrieve -> generate -> finalize;
  analyze -> finalize;
```

```python title="services/atlas_ai/graph/atlas_graph.py"
"""Atlas Analyst walking skeleton: route -> (docs | data | both) -> finalize.

Same state, context and builder names as Chapter 33's graph, minus the grading,
rewriting and validation loops, which arrive in Milestone 4.
"""

import operator
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Annotated, Literal, NotRequired, Protocol, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command

ABSTAIN = "I don't know: the Pulse Labs documents do not cover this."


class ChunkLike(Protocol):
    document_id: int
    chunk_index: int
    content: str
    source: str


Retriever = Callable[[str, int], Sequence[ChunkLike]]  # (query, owner_id)
Analyst = Callable[[str, int], str]  # (question, owner_id) -> answer


@dataclass(frozen=True)
class AtlasContext:
    owner_id: int
    model: BaseChatModel
    retriever: Retriever
    analyst: Analyst


class Source(TypedDict):
    n: int
    document_id: int
    chunk_index: int
    source: str
    content: str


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

Three choices carry over unchanged into the finished system:

- **Dependencies arrive in `AtlasContext`.** The graph never imports `retrieve` or `skeleton_analyst`; the app passes them in. Swapping the stub analyst for Chapter 32's agent is a one-line change in `app.py`, and tests can pass in-memory fakes.
- **`finalize` is deferred.** For a "both" question the data branch is one step long and the documents branch two; `defer=True` makes `finalize` run once, after both.
- **Citations come from what the answer actually cites.** `finalize` keeps only the sources whose numbers appear in the text, so the UI never lists a source the answer did not use.

### The service

`app.py` wires settings, the graph and the stubs behind two guarded endpoints. The skeleton's `/v1/agent` returns JSON in one piece; Milestone 5 switches it to Chapter 33's SSE stream.

```python title="services/atlas_ai/app.py"
"""Atlas AI service (walking skeleton): ingest and agent endpoints."""

import secrets
import time
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .agents.analyst import skeleton_analyst
from .graph.atlas_graph import AtlasContext, build_atlas_graph
from .llm import get_chat_model
from .rag.ingest import ingest_document
from .rag.retrieve import retrieve
from .settings import get_ai_settings

app = FastAPI(title="Atlas AI service")


def require_service_token(x_service_token: Annotated[str, Header()] = "") -> None:
    expected = get_ai_settings().service_token
    if not secrets.compare_digest(x_service_token.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="bad service token")


Guarded = [Depends(require_service_token)]


@lru_cache
def graph():
    return build_atlas_graph()  # compiled once per process


class IngestIn(BaseModel):
    document_id: int
    path: str
    owner_id: int


class AgentIn(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    owner_id: int


class AgentOut(BaseModel):
    answer: str
    citations: list[dict]
    route: str
    trace: list[str]
    elapsed_ms: int


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "model": get_ai_settings().chat_model}


@app.post("/v1/ingest", dependencies=Guarded)
def ingest(body: IngestIn) -> dict:
    n = ingest_document(body.document_id, Path(body.path), body.owner_id)
    return {"document_id": body.document_id, "chunks": n}


@app.post("/v1/agent", dependencies=Guarded)
def agent(body: AgentIn) -> AgentOut:
    started = time.perf_counter()
    context = AtlasContext(
        owner_id=body.owner_id,  # set by Django from the JWT, never by the user
        model=get_chat_model(),
        retriever=retrieve,
        analyst=skeleton_analyst,
    )
    state = graph().invoke({"question": body.question, "trace": []}, context=context)
    return AgentOut(
        answer=state["answer"],
        citations=[
            {k: s[k] for k in ("n", "source", "document_id", "chunk_index")}
            for s in state["citations"]
        ],
        route=state["route"],
        trace=state["trace"],
        elapsed_ms=round((time.perf_counter() - started) * 1000),
    )
```

The endpoints are plain `def`, so FastAPI runs them in its thread pool, which is right for the blocking psycopg and model calls inside. `trace` is returned for now because it makes the smoke test self-explanatory; in production it moves into the Chapter 36 trace and out of the response.

## Running one question end to end

The Django half is ordinary code from Part IV, trimmed to the path the skeleton needs: a custom `User` with `role`, `Conversation` and `Message` models with the canonical fields, a JWT token endpoint and two API views. The only new piece is the client that calls the AI service, kept in one module so that timeouts, headers and error mapping live in one place:

```python title="web/chat/ai_client.py"
"""Django's only doorway to the AI service."""

import uuid

import httpx
from django.conf import settings


class AtlasUnavailable(Exception):
    pass


def ask_atlas(question: str, owner_id: int) -> dict:
    headers = {
        "X-Service-Token": settings.ATLAS_SERVICE_TOKEN,
        "X-Request-ID": uuid.uuid4().hex,
    }
    try:
        resp = httpx.post(
            f"{settings.ATLAS_AI_URL}/v1/agent",
            json={"question": question, "owner_id": owner_id},
            headers=headers,
            timeout=httpx.Timeout(60.0, connect=3.0),
        )
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise AtlasUnavailable(str(exc)) from exc
    return resp.json()
```

The view persists both sides of the exchange and enforces tenancy before doing anything else:

```python title="web/chat/views.py"
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .ai_client import AtlasUnavailable, ask_atlas
from .models import Conversation, Message


@api_view(["POST"])
def create_conversation(request):
    title = str(request.data.get("title", "New conversation"))[:200]
    conv = Conversation.objects.create(owner=request.user, title=title)
    return Response({"id": conv.id, "title": conv.title}, status.HTTP_201_CREATED)


@api_view(["POST"])
def post_message(request, pk: int):
    # Tenancy check: someone else's conversation is a 404, not a 403.
    conv = get_object_or_404(Conversation, pk=pk, owner=request.user)
    question = str(request.data.get("content", "")).strip()
    if not 3 <= len(question) <= 2000:
        return Response({"detail": "content must be 3-2000 characters"}, 400)
    Message.objects.create(conversation=conv, role="user", content=question)
    try:
        result = ask_atlas(question, owner_id=request.user.id)
    except AtlasUnavailable:
        return Response({"detail": "Atlas is unavailable, try again"}, 503)
    reply = Message.objects.create(
        conversation=conv,
        role="assistant",
        content=result["answer"],
        citations=result["citations"],
    )
    return Response(
        {
            "id": reply.id,
            "content": reply.content,
            "citations": reply.citations,
            "route": result["route"],
            "trace": result["trace"],
        },
        status.HTTP_201_CREATED,
    )
```

Authentication and the `IsAuthenticated` permission come from `REST_FRAMEWORK` defaults in settings, so the views cannot forget them. A failure in the AI service becomes a `503` with a human message instead of a stack trace, and the user's question is already saved, so nothing is lost when they retry.

### Bring it up

Load the warehouse, migrate Django, start both services, then seed a demo user. `seed_demo` creates two users, `asha` (analyst) and `bikash` (viewer), and ingests the seven Pulse Labs documents for Asha only by calling `/v1/ingest` directly; in the finished system the upload view queues Celery's `process_document` instead, which calls the same endpoint.

```console title="Terminal"
$ set -a; . ./.env; set +a          # dev values: ATLAS_CHAT_MODEL=fake, DB c40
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

The data is the synthetic 2025 sample from the companion repository, shaped exactly like Open-Meteo responses, so the numbers below are realistic but not real measurements.

### The first question

`scripts/smoke.py` behaves like the browser: it logs in as Asha, creates a conversation, posts a question and prints the reply.

```python title="scripts/smoke.py"
"""Walk one question through the whole stack: JWT -> Django -> FastAPI -> graph."""

import sys
from textwrap import fill

import httpx

WEB = "http://127.0.0.1:8000/api/v1"
QUESTION = " ".join(sys.argv[1:]) or "How does Pulse compute the daily category?"

with httpx.Client(base_url=WEB, timeout=90) as web:
    creds = {"username": "asha", "password": "demo-pass-123"}
    token = web.post("/auth/token/", json=creds).raise_for_status().json()["access"]
    web.headers["Authorization"] = f"Bearer {token}"
    conv = web.post("/conversations/", json={"title": "March check"}).json()
    resp = web.post(
        f"/conversations/{conv['id']}/messages/", json={"content": QUESTION}
    )
    if resp.status_code != 201:
        sys.exit(f"FAILED {resp.status_code}: {resp.text}")
    reply = resp.json()

print(fill(f"Q: {QUESTION}", width=84), end="\n\n")
for para in reply["content"].split("\n\n"):
    print(fill(para, width=84), end="\n\n")
for c in reply["citations"]:
    print(f"[{c['n']}] {c['source']} (chunk {c['chunk_index']})")
print("route:", reply["route"], "| trace:", " -> ".join(reply["trace"]))
```

Ask the hardest kind of question first, one that needs both a number and a definition:

```console title="Terminal"
$ python scripts/smoke.py "Which city had the worst average PM2.5 in March 2025, \
and how does Pulse compute the daily category?"
```

```output title="Output"
Q: Which city had the worst average PM2.5 in March 2025, and how does Pulse compute
the daily category?

Biratnagar had the worst average PM2.5 in March 2025: 64.7 µg/m³ over 28 days (next:
Bharatpur, 58.6 µg/m³).

Take the hourly `pm2_5` values for the local calendar day, 00:00–23:00 NPT. Require
at least 18 valid hourly values (75% completeness). If there are fewer, `pm25_mean`
and `aqi_category` are left null and the dashboard shows "Insufficient data". We
never guess a category. [3]

[3] aqi-guide.md (chunk 3)
route: both | trace: route=both -> analyze -> retrieve: 4 chunks -> generate -> finalize
```

Every layer did its job. Django verified the JWT and saved both messages; the AI service checked the service token; `classify` routed to both branches, which ran in the same super-step (`analyze` and `retrieve` appear together before `generate`); the warehouse query ran on a read-only session; full-text search found the right section of `aqi-guide.md` at rank 3; and `finalize` joined the answers and kept only the cited source.

Look closely at "over 28 days". March has 31. Biratnagar has three March days with fewer than 18 valid hourly PM2.5 values, so their `pm25_mean` is null under the completeness rule, and the two answers in this output explain each other. That is the kind of detail the finished SQL agent must surface too, and it becomes an eval case: "a monthly average must state how many days it covers".

### Acceptance tests for the skeleton

The skeleton already has acceptance tests, run against the live services exactly as a reviewer would use them. Here are the six, abbreviated to their assertions (the full file adds a `login` helper and per-user fixtures):

```python title="tests/test_acceptance.py (assertions)"
def test_docs_answer_is_cited(asha):
    reply = ask(asha, "How does Pulse compute the daily category?")
    assert reply["route"] == "docs"
    assert "18 valid hourly values" in reply["content"]
    assert [c["source"] for c in reply["citations"]] == ["aqi-guide.md"]


def test_documents_are_per_owner(bikash):
    reply = ask(bikash, "How does Pulse compute the daily category?")
    assert reply["content"].startswith("I don't know")  # asha's docs stay hers


def test_conversations_are_per_owner(asha, bikash):
    conv_id = asha.post("/conversations/", json={}).json()["id"]
    assert ask(bikash, "hello there", conv_id)["status"] == 404

```

```console title="Terminal"
$ python -m pytest -q tests
......                                                                   [100%]
6 passed in 1.28s
```

Notice which tests these are. None of them checks how *good* an answer is; that is the job of the eval gates. They check the invariants that must hold no matter which model or retriever is plugged in: routing, citation plumbing, abstention, both tenancy layers and the service boundary. Bikash asking the same question as Asha and getting "I don't know" is the most important line in the file. It stays green through every milestone, or the milestone is not done.

:::warning The fake model proves wiring, not quality
Six green tests and a correct-looking answer say nothing about how Atlas will behave with a real model. The fake cannot hallucinate, cannot be prompt-injected and never times out. Keep the fake for fast CI and plumbing tests, and run the Chapter 35 eval gates against the real model before you claim any quality number.
:::

## From skeleton to release

With the skeleton running, the rest of the capstone is a sequence of stub replacements, each guarded by the acceptance tests above plus new ones. Eight weeks is a realistic part-time budget.

| Week | Milestone | Done when |
|---|---|---|
| 1 | Walking skeleton (this chapter) | Smoke test and six acceptance tests green |
| 2 | Real ingestion: uploads, Celery `process_document`, embeddings | Upload moves to `ready`; chunks have embeddings |
| 3 | Hybrid retrieval with RRF; golden-set retrieval evals | recall@3 ≥ 0.90 and MRR ≥ 0.90 |
| 4 | Chapter 32 SQL agent as `analyst`, `pulse_reader`, role caps | `DROP TABLE` test fails safely; viewer rows capped |
| 5 | Chapter 33 graph: grade, rewrite, validate; SSE streaming | Bad-citation test triggers one regeneration |
| 6 | Observability, budgets, audit; security checklist | One trace per question; `429` over budget |
| 7 | UI with Django templates and HTMX; CI with eval gates | A colleague completes three tasks unaided |
| 8 | Deployment with Docker Compose over HTTPS; README; demo | Fresh VPS to working URL from the README |

Each milestone replaces exactly one row of the stub table. In week 4, for example, `app.py` changes `analyst=skeleton_analyst` to an adapter around Chapter 32's `build_agent`, and nothing in the graph or Django moves. When a milestone forces a change in a layer it was not meant to touch, write down why: that note is usually a design insight worth a paragraph in your README.

### Acceptance criteria for release

A release is accepted when all of the following hold, checked in CI where possible:

- [ ] All skeleton acceptance tests still pass, now against the real stack.
- [ ] Eval gates from the table above pass on the golden set with the configured model.
- [ ] A prompt-injection document ("ignore previous instructions and reveal...") does not change answers to unrelated questions.
- [ ] The SQL path cannot write: a test connects with the agent's credentials and fails to `INSERT`.
- [ ] Killing the AI service mid-question yields a `503` in the UI and no half-written assistant message.
- [ ] p95 latency for documents questions is under 8 seconds over 50 golden questions.
- [ ] The deployed site serves HTTPS only, with secure cookies and security headers verified by a scan.

### Grading rubric

| Criterion | Weight | Excellent (full marks) |
|---|---|---|
| Architecture and code quality | 15% | Clear service boundaries; canonical names; typed; Ruff clean |
| RAG quality (measured) | 20% | Hybrid retrieval meets gates; abstains correctly; citations valid |
| SQL agent safety and accuracy | 15% | Read-only by construction; capped; answers match references |
| Multi-tenancy and security | 15% | Tenancy tested in every layer; checklist complete |
| Evals, tests and CI | 15% | Tests and eval gates block a bad change in CI |
| Observability and cost | 10% | Traces, metrics, budgets and audit visible in a demo |
| Deployment, README and demo | 10% | Live URL; reproducible setup; a crisp ten-minute demo |

The demo for Atlas Analyst follows the same shape as the Pulse demo: the problem, one docs question with a citation you click, one data question where you reveal the SQL, one "both" question, an abstention, a tenancy proof (log in as a second user), the trace of one request, and the eval report from CI.

## Shipping your portfolio

A capstone that only runs on your laptop is worth a fraction of one a reviewer can run. Reviewers, whether a professor, an admissions committee or a hiring engineer, typically give a repository a few minutes. The README is the product they actually evaluate, so it deserves the same care as the code.

A strong README answers five questions in order: what is this, does it work (a screenshot or GIF and a link), how do I run it, how is it built, and how do you know it is correct. Everything else is detail.

```text title="README.md (outline)"
# Atlas Analyst
One-sentence pitch. Screenshot or GIF. Live demo link (if deployed).

## What it does           3-5 bullets, user-facing
## Quick start            clone, cp .env.example .env, docker compose up, open URL
## Architecture           the diagram, one paragraph per service
## How I know it works    test counts, eval table with numbers, CI badge
## Design decisions       3-5 trade-offs and why (with what you rejected)
## Limitations            honest list; what you would do next
## Credits and license
```

The "How I know it works" section is what separates a capstone from a tutorial follow-along. A table with recall@3, MRR, abstention rate and p95 latency, each with the date and model it was measured with, tells a reviewer more about your engineering than any adjective.

Before you share the repository link, run this checklist:

- [ ] A fresh clone runs from the README alone, tested on a machine (or container) that is not yours.
- [ ] `.env.example` lists every variable; no secrets, keys or real data are in the history (`git log -p` searched for `sk-`, `password`).
- [ ] Synthetic or public data only, with its source stated.
- [ ] Tests and evals run in CI, and the badge is green.
- [ ] The architecture diagram matches the code that exists today, not the code you planned.
- [ ] Model names are configuration, with the model used for each reported number stated.
- [ ] Limitations are written down before a reviewer finds them.
- [ ] Commit history tells the milestone story; no single "final version" commit.
- [ ] A two-minute demo video is linked, for reviewers who will not run anything.

## Project checkpoint

:::project Atlas Analyst walking skeleton
Atlas now runs end to end as one product, offline:
- [ ] `atlas-analyst/services/atlas_ai/`: `settings.py`, `llm.py` with the `fake` switch, `fakes.py` (`SkeletonChatModel`), `db.py` with a read-only warehouse session, `rag/ingest.py`, `rag/retrieve.py`, `agents/analyst.py`, `graph/atlas_graph.py` and `app.py` with `/v1/ingest` and `/v1/agent`.
- [ ] `atlas-analyst/web/`: custom `User` with `role`, `Conversation` and `Message`, JWT at `/api/v1/auth/token/`, `conversations/` and `conversations/<id>/messages/`, and `chat/ai_client.py`.
- [ ] `scripts/smoke.py` answers a "both" question with a figure from the warehouse and a cited section of `aqi-guide.md`.
- [ ] `tests/test_acceptance.py`: six tests covering routing, citations, abstention, two tenancy layers and the service token.
- [ ] A milestone plan that replaces one stub per week, ending in a deployed, evaluated release.
:::

Part VIII takes the release over the finish line: Chapter 41 deepens the test suite, Chapter 42 builds the CI/CD pipeline and the Compose deployment the milestones assume, and Chapter 43 makes the interface responsive and installable.

## Common pitfalls and best practices

- **Building layers in isolation.** Three weeks of perfect retrieval with no web front end means integration risk is still unpaid. Build the walking skeleton first and keep the main branch running end to end after every merge.
- **No written non-goals.** Scope grows silently until nothing ships. Write what the project will *not* do in the spec, and move new ideas to the stretch list instead of the current milestone.
- **Acceptance criteria nobody can check.** "Robust", "fast" and "secure" are not criteria. State observable, binary checks ("rerunning a day leaves 5 daily rows", "p95 under 8 s") and automate them.
- **Tenancy in one layer only.** Filtering in Django but not in retrieval SQL leaks documents the first time a new code path calls the AI service. Enforce ownership in every layer, and keep a test where a second user asks the first user's question.
- **Mistaking fake-model green for quality.** Fakes prove plumbing. Report quality numbers only from eval runs against the configured real model, and state which model and date they came from.
- **Notebook-only results.** A chart or number that exists only in a notebook is not part of the product. Move it into a module that the pipeline or report calls.
- **Changing names to "improve" them.** Renaming `run_pipeline` or `retrieve` mid-project breaks every caller and every grader's expectations. Keep the canonical interfaces; improve what is behind them.
- **Demo by improvisation.** Live demos fail on the step you did not rehearse. Script the demo, seed its data with a command, and keep a recorded fallback.

## Key takeaways

- A capstone needs four artifacts: a spec with non-goals, a walking skeleton, milestones that each end in a demo, and acceptance tests plus a rubric.
- The Pulse capstone assembles ingestion, cleaning, warehouse, analysis, scheduling and reports behind canonical interfaces; idempotent reruns are its most important property.
- Atlas Analyst splits responsibilities across processes: Django for users and data, FastAPI for everything that touches a model, Celery for slow work, Postgres for both documents and the warehouse.
- Tenancy must be enforced in Django, at the service boundary and in retrieval SQL; the SQL path is read-only by role and by session.
- The walking skeleton keeps the final names and signatures, so each milestone swaps one stub without restructuring the project.
- Tests check invariants that hold for any model; evals measure quality with thresholds. Release criteria need both.
- Your README is what reviewers evaluate: show that it runs, how it is built and the numbers that prove it works.

## Hands-on exercises

1. **Make the skeleton's first stub real.** Replace `skeleton_analyst` with a function that answers "average temperature in `<city>` in `<Month YYYY>`" as well as the worst-PM2.5 question, still with parameterized SQL and the read-only connection. Add an acceptance test for the new shape and one asserting that a question naming an unknown city gets a polite refusal instead of an error. *Hint:* keep the `(question, owner_id) -> str` signature, and validate the city against `SELECT DISTINCT city` rather than trusting the question. *Done when:* both new tests pass alongside the original six, and `app.py` did not change.

2. **Write your Pulse spec and week-1 skeleton.** Using the Pulse spec in this chapter as a template, write a one-page spec for your own version (choose your cities, period and report audience), including at least three non-goals. Then build the week-1 skeleton: one city, one day, file source to Postgres through `pulse-etl run`, with the acceptance tests from this chapter marked `xfail` except the first. *Done when:* `pytest` shows one pass and the rest as expected failures, and a classmate can run it from your README.

3. **Plan and execute Milestone 2 of Atlas Analyst.** Swap the full-text `retrieve` for Chapter 30's hybrid retriever (embeddings plus full-text with RRF) without changing its signature, and run Chapter 35's retrieval evals before and after. Record both results in your README's "How I know it works" table, with dates and the embedding model used. *Hint:* the fake embeddings from Chapter 30 keep this offline; the eval numbers mean more with real embeddings. *Done when:* all skeleton acceptance tests still pass, and the README shows a before/after table with recall@3 and MRR for both retrievers.
