#!/usr/bin/env bash
# Nightly Postgres backup with a restore test. Usage: backup.sh <database>
# Connection settings come from the standard PGHOST/PGUSER/PGPASSWORD variables.
set -euo pipefail

DB=${1:?usage: backup.sh <database>}
DIR=${BACKUP_DIR:-/srv/atlas/backups}
KEEP_DAYS=${KEEP_DAYS:-14}
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
FILE="$DIR/$DB-$STAMP.dump"
SCRATCH="restore_check_$$"

mkdir -p "$DIR"
pg_dump --format=custom --no-owner --file="$FILE" "$DB"

# A backup you have never restored is a hope, not a backup.
createdb "$SCRATCH"
trap 'dropdb --if-exists "$SCRATCH"' EXIT
pg_restore --no-owner --exit-on-error --dbname="$SCRATCH" "$FILE"
tables=$(psql -XAtq -d "$SCRATCH" -c \
    "select count(*) from information_schema.tables where table_schema='public'")
migrations=$(psql -XAtq -d "$SCRATCH" -c "select count(*) from django_migrations")

echo "backup $FILE ($(du -h "$FILE" | cut -f1)): restored $tables tables," \
    "$migrations migrations"
find "$DIR" -name "$DB-*.dump" -mtime "+$KEEP_DAYS" -print -delete
