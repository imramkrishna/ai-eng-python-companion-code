#!/usr/bin/env bash
# Cron wrapper for the Pulse daily run: explicit env, one instance, bounded time.
set -euo pipefail

export TZ=Asia/Kathmandu
export PATH=/usr/local/bin:/usr/bin:/bin
PROJECT_DIR=/home/claude/work/c18
LOCK_FILE=/tmp/pulse-etl.lock
LOG_FILE="$PROJECT_DIR/logs/etl-$(date +%Y-%m-%d).log"

cd "$PROJECT_DIR"
exec >>"$LOG_FILE" 2>&1               # everything below goes to the dated log
echo "$(date -Is) start pid=$$ args=$*"

# -n: give up at once if another run holds the lock; -E 75: exit code for "busy"
exec flock -n -E 75 "$LOCK_FILE" \
    timeout --kill-after=30s 45m \
    /root/.local/bin/uv run --quiet python -m pulse.scheduler once "$@"
