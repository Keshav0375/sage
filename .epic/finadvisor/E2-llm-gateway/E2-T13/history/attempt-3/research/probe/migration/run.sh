#!/usr/bin/env bash
# E2-T13 probe of migration 0010 on PostgreSQL 17, on a COPY of the worktree.
# Own containers (t13-mig-*), own ports, own out/ folder: other parts share research/probe/.
# usage, in this order: bash run.sh clean | setup | red | green | probe | mutate | clean
set -u
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13
P=/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T13/research/probe
S=/private/tmp/claude-501/s/498598513722/scratchpad/t13-mig
OUT=$P/migration/out
PG_PORT=27531
VK_PORT=27532
PY=$S/repo/backend/.venv/bin/python
export PYTHONDONTWRITEBYTECODE=1
export DB_HOST=127.0.0.1 DB_PORT=$PG_PORT DB_NAME=probe DB_USER=postgres DB_PASSWORD=probe
export VALKEY_URL=redis://127.0.0.1:$VK_PORT/0
export FA_OWNER_PASSWORD=probe-owner FA_APP_PASSWORD=probe-app
export FA_WORKER_PASSWORD=probe-worker FA_EVAL_PASSWORD=probe-eval
unset REQUIRE_SERVICES KAFKA_COMPOSE KAFKA_BOOTSTRAP VIRTUAL_ENV
mkdir -p "$OUT" "$S"
d() { local t=$1; shift; perl -e 'alarm shift; exec @ARGV' "$t" docker "$@"; }
pt() { ( cd "$S/repo/backend" && PYTHONPATH="$S/repo/backend" "$PY" -m pytest -p no:cacheprovider -q -rfEs --tb=short "$@" ); }
mig="$P/0010_tenant_budgets.py"
dest="$S/repo/backend/migrations/versions/0010_tenant_budgets.py"

case "${1:-}" in
  setup)
    { for port in $PG_PORT $VK_PORT; do
        lsof -nP -iTCP:$port -sTCP:LISTEN && { echo "port $port busy"; exit 1; }
      done
      rsync -a --delete --exclude .git --exclude .venv --exclude __pycache__ --exclude .env "$W"/ "$S/repo"/
      ( cd "$S/repo" && git init -q && git add -A && git -c user.email=probe@x -c user.name=probe commit -qm base )
      ( cd "$S/repo/backend" && POETRY_VIRTUALENVS_IN_PROJECT=true poetry install --with dev --no-interaction -q ) || { echo "poetry install failed"; exit 1; }
      d 120 run -d --name t13-mig-pg -p 127.0.0.1:$PG_PORT:5432 -e POSTGRES_PASSWORD=probe \
        -e POSTGRES_DB=probe pgvector/pgvector:0.8.5-pg17
      d 120 run -d --name t13-mig-vk -p 127.0.0.1:$VK_PORT:6379 valkey/valkey:8.1.13-alpine
      for _ in $(seq 60); do d 10 exec t13-mig-pg pg_isready -h 127.0.0.1 -U postgres && break; sleep 1; done
      which psql pg_dump
      "$PY" -m pytest --version
    } 2>&1 | tee "$OUT/00-setup.txt" ;;
  red)
    cp "$mig" "$dest"
    "$PY" -I "$P/apply.py" "$S/repo" red
    pt tests -m integration 2>&1 | tail -80 | tee "$OUT/01-red.txt" ;;
  green)
    "$PY" -I "$P/apply.py" "$S/repo" green
    pt tests -m integration 2>&1 | tail -60 | tee "$OUT/02-green.txt" ;;
  probe)
    cp "$P/test_zz_probe_budget.py" "$S/repo/backend/tests/integration/"
    pt tests/integration/test_zz_probe_budget.py -s 2>&1 | tail -60 | tee "$OUT/03-probe.txt"
    mv "$S/repo/backend/tests/integration/test_zz_probe_budget.py" "$S/probe-done.py" ;;
  mutate)
    sed '/OWNER TO fa_owner/d' "$mig" > "$dest"
    pt tests/integration/test_rls_roles.py -k "owner or startup" 2>&1 | tail -40 | tee "$OUT/04-mutate-owner.txt"
    cp "$mig" "$dest" ;;
  clean)
    d 60 rm -f -v t13-mig-pg t13-mig-vk
    d 30 ps -a --filter name=t13-mig ;;
  *) echo "usage: run.sh setup|red|green|probe|mutate|clean"; exit 2 ;;
esac
