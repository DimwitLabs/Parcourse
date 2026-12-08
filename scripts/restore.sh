#!/usr/bin/env bash
# Loads a dump made by backup.sh over the bundled Postgres. This replaces
# everything currently in the database.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

dump="${1:?usage: restore.sh <dump.sql.gz>}"

read -rp "This replaces the contents of the running database. Type yes to continue: " answer
[ "$answer" = "yes" ] || { echo "Cancelled."; exit 1; }

gunzip -t "$dump"

# Loaded beside the live database and swapped in last, so a dump that fails leaves the live one as it was.
docker compose exec -T db dropdb --if-exists -U parcourse parcourse_restoring
docker compose exec -T db createdb -U parcourse parcourse_restoring
gunzip -c "$dump" | docker compose exec -T db psql -q -v ON_ERROR_STOP=1 --single-transaction -U parcourse -d parcourse_restoring
docker compose exec -T db dropdb --force --if-exists -U parcourse parcourse
docker compose exec -T db psql -q -U parcourse -d postgres -c 'ALTER DATABASE parcourse_restoring RENAME TO parcourse'

echo "Restored from $dump. Restart the backend so it reconnects: docker compose restart backend"
