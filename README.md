# AI Engineering with Python — Companion Code

Companion repository for *AI Engineering with Python* by Ram Krishna Yadav.

When the book says "see the companion code" or "the full file is in the companion repository",
this is where to look.

## Layout

```
ai-engineering-with-python/
├── scripts/
│   └── make_sample_data.py     # generates the Pulse sample dataset (Chapter 1)
├── data/
│   ├── pulse_hourly_2025.csv   # tidy hourly data, 5 cities, 43,800 rows
│   ├── raw/                    # Open-Meteo-shaped JSON, stations.xlsx, messy legacy CSV, field notes
│   ├── docs/                   # Pulse Labs internal documents used by Atlas (RAG chapters)
│   └── eval/
│       ├── atlas_golden.jsonl      # 30-question golden set (Chapter 35)
│       └── atlas_golden_v2.jsonl   # 80-case suite with adversarial traps (Chapter 47)
└── chapters/
    ├── c01/ … c52/             # the code each chapter ran, as written and tested for the book
```

## Quick start

```bash
uv venv && source .venv/bin/activate
uv pip install pandas numpy openpyxl
python scripts/make_sample_data.py              # regenerates data/ (deterministic)
python scripts/make_sample_data.py --years 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 --out bigdata
```

The Pulse data is synthetic but shaped exactly like Open-Meteo's weather and air-quality
responses, so every number in the book can be reproduced offline. Live data comes from
`https://api.open-meteo.com/v1/forecast` and `https://air-quality-api.open-meteo.com/v1/air-quality`
(free, no key).

## Notes on the chapter folders

- Each `chapters/cNN/` folder is that chapter's working project. Install its dependencies from
  the `pyproject.toml` inside it where one exists, or from the `uv add` commands in the chapter.
- Some chapter folders contain small stand-in versions of modules from earlier chapters, so that
  each chapter runs on its own. The canonical version of a module is the one in the chapter that
  introduces it (for example `pulse/clean.py` in `c11`, `pulse/etl.py` in `c17`).
- Database chapters expect PostgreSQL 16 with pgvector at `localhost:5432`
  (`postgres`/`postgres`); Redis chapters expect Redis at `localhost:6379`.
- Model calls read the model name and keys from environment variables (`ATLAS_AI_CHAT_MODEL`,
  `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, …). Tests use fake models and run offline.
- Large generated files (caches, downloaded packages, generated datasets) were left out; rerun
  the scripts to recreate them.
# ai-eng-python-companion-code
