#!/usr/bin/env bash
# Second probe run: the EXPLAINs again (run 1 lost them to DEALLOCATE ALL), the old code on 0009,
# and the whole backend suite on a copy with the pins patched. Needs `run.sh setup` done once
# (venv in the scratchpad copy). usage: bash run2.sh all
set -u
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T17
P=/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T17/research/probe
S=/private/tmp/claude-501/s/498598513722/scratchpad/t17
OUT=$P/out
export PROBE_PORT=${PROBE_PORT:-25437}
export PYTHONDONTWRITEBYTECODE=1
d() { local t=$1; shift; perl -e 'alarm shift; exec @ARGV' "$t" docker "$@"; }
psqlc() { local db=$1 user=$2; shift 2; d 600 exec -i t17-pg psql -U "$user" -d "$db" -v ON_ERROR_STOP=1 "$@"; }
be() { ( cd "$S/repo/backend" && PYTHONPATH="$P:$S/repo/backend" poetry run python "$P/run_env.py" "$@" ); }
mig="$S/repo/backend/migrations/versions/0009_conversation_routes.py"

d 60 rm -f -v t17-pg >/dev/null 2>&1
d 60 run -d --name t17-pg --shm-size=512m -p 127.0.0.1:$PROBE_PORT:5432 -e POSTGRES_PASSWORD=probe \
  -e POSTGRES_DB=probe pgvector/pgvector:0.8.5-pg17 -c shared_buffers=256MB || exit 1
for _ in $(seq 60); do d 10 exec t17-pg pg_isready -h 127.0.0.1 -U postgres && break; sleep 1; done
export APP_PASSWORD; APP_PASSWORD=$(cd "$S/repo/backend" && poetry run python -c 'from tests.conftest import TEST_ENV; print(TEST_ENV["FA_APP_PASSWORD"])')

rm -f "$mig"
be python -m alembic upgrade 0008 > "$OUT/20-upgrade.txt" 2>&1
psqlc probe postgres -f - < "$P/seed.sql" >> "$OUT/20-upgrade.txt" 2>&1
be python "$P/explain.py" before before > "$OUT/21-explain-before.txt" 2>&1
be python "$P/explain.py" new-image-on-0008 after list_typical has_conversation page_first display_name > "$OUT/22-new-sql-on-0008.txt" 2>&1
cp "$P/0009_conversation_routes.py" "$mig"
PROBE_USER=fa_owner be python -m alembic upgrade head >> "$OUT/20-upgrade.txt" 2>&1
psqlc probe postgres -c analyze >> "$OUT/20-upgrade.txt" 2>&1
be python "$P/explain.py" after after > "$OUT/23-explain-after.txt" 2>&1
{ psqlc probe postgres -c "drop index conversations_list_idx" -c "analyze conversations"
  be python "$P/explain.py" no-list-index after list_heavy_first list_heavy_next list_typical
  psqlc probe postgres -c "create index conversations_list_idx on conversations (tenant_id, user_id, updated_at, id)" -c "analyze conversations"
  be python "$P/explain.py" full-list-index after list_heavy_first list_typical
  # half of the heavy user's rows deleted: does the partial index matter?
  psqlc probe postgres -c "update conversations set deleted_at = now() where user_id = md5('user1')::uuid and updated_at > timestamptz '2026-10-01' + interval '25000 seconds'" -c "analyze conversations"
  be python "$P/explain.py" full-list-index-half-deleted after list_heavy_first
  psqlc probe postgres -c "drop index conversations_list_idx" -c "create index conversations_list_idx on conversations (tenant_id, user_id, updated_at, id) where deleted_at is null" -c "analyze conversations"
  be python "$P/explain.py" partial-list-index-half-deleted after list_heavy_first
} > "$OUT/24-list-index.txt" 2>&1
psqlc probe postgres -c "create database old" >/dev/null
{ PROBE_DB=old be python -m alembic upgrade head; PROBE_DB=old PROBE_USER=fa_app be python "$P/oldimage.py"; echo "exit $?"; } > "$OUT/25-old-code-on-0009.txt" 2>&1

# whole backend suite on a patched copy
rsync -a --exclude .git --exclude .venv --exclude __pycache__ "$W"/ "$S/repo"/
cp "$P/0009_conversation_routes.py" "$mig"
python3 -I "$P/patch_pins.py" "$S/repo" > "$OUT/26-tests-patched.txt" 2>&1
( cd "$S/repo" && git add -A && git -c user.email=probe@x -c user.name=probe commit -qm patched )
{ echo "### integration (as CI, no Valkey and no Kafka here)"
  ( cd "$S/repo/backend" && PROBE_DB=probe poetry run python "$P/run_env.py" python -m pytest -q -p no:cacheprovider -rfE -m integration 2>&1 | tail -60 )
  echo "### not integration"
  ( cd "$S/repo/backend" && poetry run pytest -q -p no:cacheprovider -rfE -m "not integration" 2>&1 | tail -30 )
  echo "### ruff and mypy on the migration"
  ( cd "$S/repo/backend" && poetry run ruff check migrations tests && poetry run ruff format --check migrations )
} >> "$OUT/26-tests-patched.txt" 2>&1

d 60 rm -f -v t17-pg
d 30 ps -a --filter name=t17-pg
echo DONE
