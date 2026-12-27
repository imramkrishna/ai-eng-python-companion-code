#!/usr/bin/env bash
# Regenerate every captured output for the chapter, on a clean c18 database.
cd /home/claude/work/c18
export PGPASSWORD=postgres
unset UV_NATIVE_TLS
pg_isready -qh localhost || service postgresql start >/dev/null 2>&1; sleep 1
psql -qAt -h localhost -U postgres -tc "select 1 from pg_database where datname='c18'" | grep -q 1 || createdb -h localhost -U postgres c18
R="uv run"
psql -q -h localhost -U postgres c18 -c "drop table if exists pipeline_runs, daily_city_stats, readings, dead_letters, apscheduler_jobs" 2>/dev/null
$R python -c "
from sqlalchemy import create_engine, text
from pulse.etl import DDL; from pulse.config import get_settings
e = create_engine(get_settings().database_url)
with e.begin() as c:
    [c.execute(text(s)) for s in DDL.split(';') if s.strip()]"
$R python demos/next_runs.py > out_next.txt 2>&1
$R python demos/schedule_demo.py > out_schedule.txt 2>&1
$R python demos/aps_demo.py > out_aps.txt 2>&1
$R python demos/retry_demo.py > out_retry.txt 2>&1
for d in $(seq 1 13); do $R python -m pulse.scheduler once --date 2025-03-$(printf %02d $d) >/dev/null 2>&1; done
{ for i in 1 2; do echo '$ uv run python -m pulse.scheduler once --date 2025-03-14'; $R python -m pulse.scheduler once --date 2025-03-14 2>&1; done; } > out_once.txt
rm -f logs/*.log
( scripts/run_etl.sh --date 2025-03-15 ) & sleep 0.5; scripts/run_etl.sh --date 2025-03-15; echo "second exit=$?" > out_flock_exit.txt; wait
cat logs/*.log > out_flock_log.txt
(psql -qAt -h localhost -U postgres c18 -c "select pg_advisory_lock(180001)" -c "select pg_sleep(4)" >/dev/null &); sleep 1
{ echo '$ uv run python -m pulse.scheduler once --date 2025-03-16; echo "exit=$?"'; $R python -m pulse.scheduler once --date 2025-03-16 2>&1; echo "exit=$?"; } > out_busy.txt; sleep 4
{ echo '$ uv run python -m pulse.scheduler once --date 2026-01-01; echo "exit=$?"'; $R python -m pulse.scheduler once --date 2026-01-01 2>&1; echo "exit=$?"; } > out_fail_raw.txt
$R python -m pulse.scheduler once --date 2026-01-02 >/dev/null 2>&1
$R python -m pulse.scheduler --json-logs once --date 2025-03-15 2>&1 | python3 -m json.tool > out_json.txt
$R python demos/alert_demo.py > out_alert.txt 2>&1
{ echo '$ uv run python -m pulse.scheduler health; echo "exit=$?"'; $R python -m pulse.scheduler health; echo "exit=$?"; } > out_health.txt 2>&1
psql -h localhost -U postgres c18 -f dashboard.sql > out_dash.txt
python3 - <<'PY'
from pathlib import Path
f = Path('out_fail_raw.txt').read_text().splitlines()
keep = [l for l in f if not (l.startswith('  File') or l.startswith('    '))]
i = next(i for i, l in enumerate(keep) if 'Traceback' in l); keep.insert(i + 1, '...')
Path('out_fail.txt').write_text("\n".join(keep) + "\n")
PY
