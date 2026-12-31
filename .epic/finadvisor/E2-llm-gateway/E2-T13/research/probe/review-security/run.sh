#!/bin/bash
# Round 2 security probe: own Postgres on 127.0.0.1:28461, moto S3, mock upstream. Cleans up its container.
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13
P=$(cd "$(dirname "$0")" && pwd); NAME=t13-r2-sec-pg
t() { perl -e 'alarm shift; exec @ARGV' "$@"; }
trap 't 60 docker stop $NAME >/dev/null; t 60 docker container rm -v $NAME >/dev/null' EXIT
t 120 docker run -d --name $NAME -e POSTGRES_USER=demo_user -e POSTGRES_PASSWORD=demo-db-password \
  -e POSTGRES_DB=finadvisor_integration -p 127.0.0.1:28461:5432 pgvector/pgvector:0.8.5-pg17 -c max_connections=300 >/dev/null || exit 1
for i in $(seq 60); do t 10 docker exec $NAME pg_isready -h 127.0.0.1 -U demo_user -d finadvisor_integration >/dev/null 2>&1 && break; sleep 1; done
export PYTHONDONTWRITEBYTECODE=1
set -a; . $W/.env.integration; set +a
export DB_HOST=127.0.0.1 DB_PORT=28461 REQUIRE_SERVICES=0 VALKEY_URL=redis://127.0.0.1:1/0
export AWS_ACCESS_KEY_ID=testing AWS_SECRET_ACCESS_KEY=testing AWS_DEFAULT_REGION=us-east-1 PERSIST_BUCKET=probe-bucket
cd $W/backend && PYTHONPATH=$W/backend t 420 .venv/bin/python $P/probe.py
