# Pulse end-to-end pipeline. Recipe lines must start with a TAB character.
PY      ?= uv run python
PERIOD  ?= $(shell $(PY) -c "import pulse.report as r; print(r.previous_month())")
START   ?= 2025-01-01
END     ?= 2025-12-31
BUILD   := reports/build/$(PERIOD)

.PHONY: all ingest test report publish email

all: ingest test publish

ingest:           ## raw Open-Meteo -> clean -> Postgres (Chapters 7-17)
	$(PY) -m pulse.etl backfill --start $(START) --end $(END)

test:             ## never publish from broken code
	$(PY) -m pytest -q tests

report:           ## Excel + HTML + PDF + manifest for one month
	$(PY) -m pulse.report --period $(PERIOD) --out $(BUILD)

publish: report   ## immutable versioned copy; no-op if the data is unchanged
	@$(PY) -c "import pulse.report_delivery as d, pathlib as p; \
	print(\"archived:\", d.archive(p.Path(\"$(BUILD)\"), p.Path(\"reports/archive\")))"

email: publish    ## send the latest version (needs PULSE_SMTP_* settings)
	$(PY) -m pulse.report_delivery --period $(PERIOD)
