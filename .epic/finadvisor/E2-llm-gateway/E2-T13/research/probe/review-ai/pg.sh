#!/bin/bash
# usage: pg.sh up | down. One container t13-rev-ai-pg on 127.0.0.1:28435, migrated.
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13
NAME=t13-rev-ai-pg
if [ "$1" = down ]; then docker stop $NAME; docker container rm -v $NAME; exit; fi
docker run -d --name $NAME -e POSTGRES_USER=demo_user -e POSTGRES_PASSWORD=demo-db-password \
  -e POSTGRES_DB=finadvisor_integration -p 127.0.0.1:28435:5432 pgvector/pgvector:0.8.5-pg17 -c max_connections=300 >/dev/null || exit 1
for i in $(seq 60); do docker exec $NAME pg_isready -h 127.0.0.1 -U demo_user -d finadvisor_integration >/dev/null 2>&1 && break; sleep 1; done
export PYTHONDONTWRITEBYTECODE=1
set -a; . $W/.env.integration; set +a; export DB_HOST=127.0.0.1 DB_PORT=28435
cd $W/backend && .venv/bin/python -m alembic upgrade head 2>&1 | tail -3
