#!/bin/bash
# E2-T13 database review probe: ./run.sh up | alembic DB ... | psql DB ... | py script | down
NAME=t13-rev-db-pg
D=$(cd "$(dirname "$0")" && pwd)
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13
tl() { perl -e 'my $t=shift; my $p=fork; if(!$p){ setpgrp(0,0); exec @ARGV; exit 127 }
  $SIG{ALRM}=sub{ kill "KILL", -$p; print STDERR "TIMEOUT after ${t}s: @ARGV\n"; exit 124 };
  alarm $t; waitpid $p,0; exit($? >> 8)' "$@"; }
export PYTHONDONTWRITEBYTECODE=1
set -a; . "$W/.env.integration"; set +a
export DB_HOST=127.0.0.1 DB_PORT=28433
PY="$W/backend/.venv/bin/python"
case "$1" in
 up) lsof -nP -iTCP:28433 -sTCP:LISTEN && exit 4
     tl 120 docker run -d --name $NAME -e POSTGRES_USER=demo_user -e POSTGRES_PASSWORD=demo-db-password -e POSTGRES_DB=fin -p 127.0.0.1:28433:5432 pgvector/pgvector:0.8.5-pg17 -c max_connections=300 >/dev/null || exit 5
     for i in $(seq 1 60); do tl 10 docker exec $NAME pg_isready -h 127.0.0.1 -U demo_user -d fin >/dev/null 2>&1 && break; sleep 1; done ;;
 alembic) db=$2; shift 2; cd "$W/backend" && DB_NAME=$db tl 120 "$PY" -m alembic "$@" ;;
 psql) db=$2; shift 2; tl 120 docker exec -i $NAME psql -X -U demo_user -d $db "$@" ;;
 py) shift; cd "$D" && tl 560 "$PY" "$@" ;;
 down) tl 60 docker stop $NAME && tl 60 docker container rm --volumes $NAME ;;
esac
