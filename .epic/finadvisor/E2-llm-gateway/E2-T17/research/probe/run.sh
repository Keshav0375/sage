#!/usr/bin/env bash
# E2-T17 probe: the candidate 0009 and SQL on a real PostgreSQL 17 (pgvector/pgvector:0.8.5-pg17).
# usage: bash run.sh setup | db | tests | clean      (in this order; each writes out/*.txt)
set -u
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T17
P=/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T17/research/probe
S=/private/tmp/claude-501/s/498598513722/scratchpad/t17
OUT=$P/out
export PROBE_PORT=${PROBE_PORT:-25437}
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$OUT" "$S"
d() { local t=$1; shift; perl -e 'alarm shift; exec @ARGV' "$t" docker "$@"; }
psqlc() { local db=$1 user=$2; shift 2; d 600 exec -i t17-pg psql -U "$user" -d "$db" -v ON_ERROR_STOP=1 "$@"; }
be() { ( cd "$S/repo/backend" && PYTHONPATH="$P:$S/repo/backend" poetry run python "$P/run_env.py" "$@" ); }
apppw() { ( cd "$S/repo/backend" && poetry run python -c 'from tests.conftest import TEST_ENV; print(TEST_ENV["FA_APP_PASSWORD"])' ); }

setup() {
  lsof -nP -iTCP:$PROBE_PORT -sTCP:LISTEN && { echo "port $PROBE_PORT busy"; return 1; }
  mkdir -p "$S/repo" && rsync -a --delete --exclude .git --exclude .venv --exclude __pycache__ "$W"/ "$S/repo"/
  # the copy must be a git repo for the tests that read git
  ( cd "$S/repo" && git init -q && git add -A && git -c user.email=probe@x -c user.name=probe commit -qm base )
  ( cd "$S/repo/backend" && POETRY_VIRTUALENVS_IN_PROJECT=true poetry install --with dev --no-interaction -q ) || return 1
  d 60 run -d --name t17-pg --shm-size=512m -p 127.0.0.1:$PROBE_PORT:5432 -e POSTGRES_PASSWORD=probe \
    -e POSTGRES_DB=probe pgvector/pgvector:0.8.5-pg17 -c shared_buffers=256MB || return 1
  for _ in $(seq 60); do d 10 exec t17-pg pg_isready -h 127.0.0.1 -U postgres && break; sleep 1; done
  psqlc probe postgres -c 'select version()'
}

dbrun() {
  export APP_PASSWORD; APP_PASSWORD=$(apppw)
  rm -f "$S/repo/backend/migrations/versions/0009_conversation_routes.py"
  { be python -m alembic upgrade 0008; echo "exit $?"; } > "$OUT/01-upgrade-0008.txt" 2>&1
  psqlc probe postgres -f - < "$P/seed.sql" > "$OUT/02-seed.txt" 2>&1
  psqlc probe postgres -c "select proname, pg_get_function_identity_arguments(oid) args, proleakproof from pg_proc where proname in ('uuid_eq','uuid_lt','uuid_gt','uuid_cmp','timestamptz_eq','timestamp_eq','timestamp_lt','texteq') order by 1,2" > "$OUT/03-leakproof.txt" 2>&1
  be python "$P/explain.py" before before > "$OUT/04-explain-before.txt" 2>&1
  be python "$P/explain.py" new-image-on-0008 after list_typical has_conversation page_first display_name > "$OUT/05-new-sql-on-0008.txt" 2>&1
  psqlc probe fa_owner -f - < "$P/locks.sql" > "$OUT/06-locks.txt" 2>&1
  bash "$P/dump.sh" > "$OUT/07-schema-0008.sql"
  cp "$P/0009_conversation_routes.py" "$S/repo/backend/migrations/versions/"
  local counts="select (select count(*) from conversations) conv, (select count(*) from messages) msg, (select count(*) from feedback) fb, (select count(*) from users) usr"
  { psqlc probe postgres -c "$counts"
    local a; a=$(perl -MTime::HiRes=time -e 'print time')
    PROBE_USER=fa_owner be python -m alembic upgrade head; echo "exit $?"
    perl -MTime::HiRes=time -e 'printf "upgrade wall seconds (incl. python start): %.2f\n", time - shift' "$a"
    psqlc probe postgres -c "$counts" -c "select version_num from alembic_version" \
      -c "select count(distinct created_at) distinct_created_at, count(*) filter (where steps is null) steps_null from messages" \
      -c "select relname, pg_size_pretty(pg_relation_size(oid)) from pg_class where relkind = 'i' and relname similar to '(messages|conversations|feedback)%' order by 1" \
      -c "analyze"
  } > "$OUT/08-upgrade-0009.txt" 2>&1
  be python "$P/explain.py" after after > "$OUT/09-explain-after.txt" 2>&1
  # the list without its own index, then with a plain (not partial) one, then back
  { psqlc probe postgres -c "drop index conversations_list_idx" -c "analyze conversations"
    be python "$P/explain.py" no-list-index after list_heavy_first list_heavy_next list_typical
    psqlc probe postgres -c "create index conversations_list_idx on conversations (tenant_id, user_id, updated_at, id)" -c "analyze conversations"
    be python "$P/explain.py" full-list-index after list_heavy_first list_heavy_next list_typical
    psqlc probe postgres -c "drop index conversations_list_idx" -c "create index conversations_list_idx on conversations (tenant_id, user_id, updated_at, id) where deleted_at is null" -c "analyze conversations"
  } > "$OUT/10-list-index.txt" 2>&1
  { PROBE_USER=fa_owner be python -m alembic downgrade 0008; echo "exit $?"
    psqlc probe postgres -c "$counts" -c "select version_num from alembic_version"
    bash "$P/dump.sh" > "$OUT/11-schema-down.sql"
    diff "$OUT/07-schema-0008.sql" "$OUT/11-schema-down.sql" && echo "SCHEMA AFTER DOWN EQUALS 0008"
    PROBE_USER=fa_owner be python -m alembic upgrade head; echo "re-upgrade exit $?"
  } > "$OUT/12-down-up.txt" 2>&1

  # behaviour
  psqlc probe postgres -c "create database beh" >/dev/null
  { PROBE_DB=beh be python -m alembic upgrade head; echo "exit $?"; PROBE_DB=beh be python "$P/behaviour.py"; echo "exit $?"; } > "$OUT/13-behaviour.txt" 2>&1

  # duplicates before the UNIQUE
  psqlc probe postgres -c "create database dup" >/dev/null
  local t=22222222-2222-2222-2222-222222222222 u=22222222-2222-2222-2222-222222222223
  local c=22222222-2222-2222-2222-222222222224 m=22222222-2222-2222-2222-222222222225
  rm -f "$S/repo/backend/migrations/versions/0009_conversation_routes.py"
  { PROBE_DB=dup be python -m alembic upgrade 0008
    psqlc dup postgres -c "insert into tenants (id,slug,kind) values ('$t','d','firm')" \
      -c "insert into users (tenant_id,id,idp_sub,role,tier,jurisdictions) values ('$t','$u','s','advisor',1,'{US}')" \
      -c "insert into conversations (tenant_id,id,user_id) values ('$t','$c','$u')" \
      -c "insert into messages (tenant_id,id,conversation_id,turn_id,role,content,status) values ('$t','$m','$c',gen_random_uuid(),'assistant','a','complete')" \
      -c "insert into feedback (tenant_id,id,message_id,user_id,score) select '$t',gen_random_uuid(),'$m','$u',1 from generate_series(1,2)"
    echo "### plain delete as fa_owner under FORCE RLS"
    psqlc dup fa_owner -c "delete from feedback"
    echo "### upgrade with duplicates"
    cp "$P/0009_conversation_routes.py" "$S/repo/backend/migrations/versions/"
    PROBE_USER=fa_owner PROBE_DB=dup be python -m alembic upgrade head; echo "exit $?"
    psqlc dup postgres -c "select version_num from alembic_version" -c "select count(*) as new_columns_left from information_schema.columns where (table_name, column_name) in (('conversations','deleted_at'),('messages','created_at'),('messages','steps'),('users','display_name'))"
  } > "$OUT/14-duplicates.txt" 2>&1
  cp "$P/0009_conversation_routes.py" "$S/repo/backend/migrations/versions/"

  # index proof on a small table
  psqlc probe postgres -c "create database tiny" >/dev/null
  { PROBE_DB=tiny be python -m alembic upgrade head
    export PROBE_DB=tiny
    for size in "2 4" "2000 10"; do for an in 0 1; do for seq in on off; do be python "$P/tiny.py" $size $an $seq; done; done; done
    echo "### mutation: the three indexes dropped"
    psqlc tiny postgres -c "drop index messages_conversation_idx, messages_turn_idx, conversations_list_idx"
    be python "$P/tiny.py" 2 4 1 off
    be python "$P/tiny.py" 2000 10 1 on
    unset PROBE_DB
  } > "$OUT/15-tiny.txt" 2>&1
}

tests() {
  cp "$P/0009_conversation_routes.py" "$S/repo/backend/migrations/versions/"
  psqlc probe postgres -c "drop database if exists beh" -c "drop database if exists dup" -c "drop database if exists tiny" >/dev/null 2>&1
  { which psql pg_dump valkey-server redis-server
    VK=$(command -v valkey-server || command -v redis-server)
    if [ -n "$VK" ]; then "$VK" --port 26437 --bind 127.0.0.1 --save '' --daemonize yes --pidfile "$S/vk.pid"; export PROBE_VALKEY_URL=redis://127.0.0.1:26437/0; fi
    ( cd "$S/repo/backend" && PROBE_DB=probe poetry run python "$P/run_env.py" python -m pytest -q -p no:cacheprovider -rfEs \
        tests/test_migrations.py tests/integration/test_v3_schema.py tests/integration/test_leak_matrix.py \
        tests/integration/test_rls_roles.py tests/integration/test_generations.py tests/integration/test_chat.py \
        tests/integration/test_principal.py tests/test_entrypoint.py tests/test_rls.py 2>&1 | tail -150 )
    [ -f "$S/vk.pid" ] && kill "$(cat "$S/vk.pid")"
  } > "$OUT/16-tests.txt" 2>&1
}

clean() {
  d 60 rm -f -v t17-pg
  d 30 ps -a --filter name=t17-pg
}

case "${1:-}" in
  setup) setup 2>&1 | tee "$OUT/00-setup.txt" ;;
  db) dbrun ;;
  tests) tests ;;
  clean) clean ;;
  *) echo "usage: run.sh setup|db|tests|clean"; exit 2 ;;
esac
