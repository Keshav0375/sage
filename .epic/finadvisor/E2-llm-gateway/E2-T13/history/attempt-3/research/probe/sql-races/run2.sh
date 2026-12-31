#!/bin/bash
# E2-T13 probe. Makes one container (t13-sql-pg), migrates it with the worktree's alembic, runs
# probe.py, removes the container and its volume. Writes budget-races-2.out beside this file.
PROBE=/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T13/research/probe/sql-races
BACKEND=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13/backend
IMAGE=pgvector/pgvector:0.8.5-pg17
NAME=t13-sql-pg
OUT="$PROBE/budget-races-2.out"

# tl SECONDS CMD...: kills the whole process group of CMD after SECONDS.
tl() { perl -e 'my $t=shift; my $p=fork; if(!$p){ setpgrp(0,0); exec @ARGV; exit 127 }
  $SIG{ALRM}=sub{ kill "KILL", -$p; print STDERR "TIMEOUT after ${t}s: @ARGV\n"; exit 124 };
  alarm $t; waitpid $p,0; exit($? >> 8)' "$@"; }

cleanup() { tl 60 docker rm -f -v "$NAME" >/dev/null 2>&1; }

exec > >(tee "$OUT") 2>&1
tl 60 docker version --format 'docker server {{.Server.Version}}' || { echo "DOCKER DID NOT ANSWER"; exit 2; }
if tl 60 docker inspect "$NAME" >/dev/null 2>&1; then echo "removing my own old $NAME"; cleanup; fi
tl 60 docker image inspect "$IMAGE" >/dev/null 2>&1 || tl 300 docker pull -q "$IMAGE" || exit 3

PORT=""
for p in 27432 27433 27434 27435; do lsof -nP -iTCP:$p -sTCP:LISTEN >/dev/null 2>&1 || { PORT=$p; break; }; done
[ -n "$PORT" ] || { echo "no free port"; exit 4; }
echo "port $PORT"

trap cleanup EXIT
tl 120 docker run -d --name "$NAME" -e POSTGRES_USER=demo_user -e POSTGRES_PASSWORD=demo-db-password \
  -e POSTGRES_DB=finadvisor_integration -p 127.0.0.1:$PORT:5432 "$IMAGE" -c max_connections=300 >/dev/null || exit 5
ready=""
for i in $(seq 1 60); do
  tl 10 docker exec "$NAME" pg_isready -h 127.0.0.1 -U demo_user -d finadvisor_integration >/dev/null 2>&1 && { ready=1; break; }
  sleep 1
done
[ -n "$ready" ] || { echo "postgres not ready"; exit 6; }

export PYTHONDONTWRITEBYTECODE=1
VENV=$(cd "$BACKEND" && tl 60 poetry env info -p 2>/dev/null)
if [ -z "$VENV" ] || ! "$VENV/bin/python" -c 'import sqlalchemy, asyncpg, alembic, pydantic_settings' 2>/dev/null; then
  VENV="${TMPDIR:-/tmp}/t13-sql-venv"
  echo "no usable poetry env; building $VENV"
  tl 60 python3.12 -m venv "$VENV" || exit 7
  tl 240 "$VENV/bin/pip" install -q sqlalchemy==2.0.49 asyncpg==0.31.0 alembic==1.20.1 greenlet pydantic pydantic-settings structlog || exit 7
fi
echo "python: $VENV"
"$VENV/bin/python" -c 'import sqlalchemy, asyncpg, sys; print(sys.version.split()[0], "sqlalchemy", sqlalchemy.__version__, "asyncpg", asyncpg.__version__)'

PGP=$PORT
set -a; . "$BACKEND/../.env.integration"; set +a
export DB_HOST=127.0.0.1 DB_PORT=$PGP
(cd "$BACKEND" && tl 120 "$VENV/bin/python" -m alembic upgrade head) || { echo "MIGRATION FAILED"; exit 8; }
(cd "$BACKEND" && tl 420 "$VENV/bin/python" "$PROBE/probe2.py" "$PGP")
echo "probe exit $?"
cleanup
trap - EXIT
echo "--- leftovers (must be empty):"
tl 60 docker ps -a --filter name=t13-sql- --format '{{.Names}}'
echo "--- end"
