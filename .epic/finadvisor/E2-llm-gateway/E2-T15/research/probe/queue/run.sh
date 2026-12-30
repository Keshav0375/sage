#!/usr/bin/env bash
# E2-T15 queue/export measurements. About 7 minutes. Run: bash run.sh > run.out 2>&1
C="$(cd "$(dirname "$0")" && pwd)"
IMG=kong:3.9.5@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
PY=python:3.12-slim
NET=fa-t15q-net
KONG=fa-t15q-kong
STUB=fa-t15q-stub
URL=http://127.0.0.1:18615
OUT="$C/out"
rm -rf "$OUT" "$C/certs"
mkdir -p "$OUT"

PULLED=0
docker image inspect "$PY" >/dev/null 2>&1 || { docker pull -q "$PY" && PULLED=1; }

cleanup() {
  docker rm -f "$KONG" "$STUB" >/dev/null 2>&1
  docker network rm "$NET" >/dev/null 2>&1
  [ "$PULLED" = 1 ] && docker rmi "$PY" >/dev/null 2>&1
  return 0
}
trap cleanup EXIT
docker rm -f "$KONG" "$STUB" >/dev/null 2>&1
docker network rm "$NET" >/dev/null 2>&1

bash "$C/certs.sh" "$C/certs" || { echo "certs failed"; exit 1; }
python3 "$C/gen.py" >"$C/kong.yml" || exit 1
docker network create "$NET" >/dev/null
docker run -d --name "$STUB" --network "$NET" -v "$C":/probe:ro "$PY" python -u /probe/stub.py >/dev/null
sleep 3
docker logs "$STUB"

start_kong() { # extra docker args
  docker rm -f "$KONG" >/dev/null 2>&1
  docker run -d --name "$KONG" --network "$NET" -p 127.0.0.1:18615:8000 -v "$C":/probe:ro \
    -e KONG_DATABASE=off -e KONG_DECLARATIVE_CONFIG=/probe/kong.yml \
    -e KONG_PLUGINS=bundled,t15q -e 'KONG_LUA_PACKAGE_PATH=/probe/plugin/?.lua;;' \
    -e KONG_NGINX_WORKER_PROCESSES=1 -e KONG_PROXY_ACCESS_LOG=off -e KONG_ANONYMOUS_REPORTS=off \
    -e 'KONG_NGINX_LOCATION_ERROR_LOG=logs/error.log crit' "$@" "$IMG" >/dev/null
  for _ in $(seq 60); do
    curl -s -m 2 -o /dev/null -w '%{http_code}' -X POST "$URL/nop" -d '{}' 2>/dev/null | grep -q '^200$' && return 0
    sleep 1
  done
  echo "KONG DID NOT START"
  docker logs "$KONG" 2>&1 | tail -30
  return 1
}

req() { # route seq body -> one result line
  local f="$OUT/body.$$"
  local m
  m=$(curl -s -m 40 -o "$f" -w '%{http_code} time=%{time_total} size=%{size_download}' \
    -H "x-seq: $2" -H 'content-type: application/json' -X POST "$URL/$1" -d "$3")
  echo "$1 seq=$2 status=$m sha=$(shasum -a 256 "$f" | cut -c1-16)"
  rm -f "$f"
}
J='{"m":"T15Q-PROMPT-MARKER"}'
S='{"stream":true,"m":"T15Q-PROMPT-MARKER"}'

echo '=== A: default TLS settings ==='
start_kong || exit 1
docker exec "$KONG" sh -c 'grep -nE "location|error_log|lua_ssl|worker_shutdown|lua_socket" /usr/local/kong/nginx-kong.conf; grep -nE "error_log|worker_shutdown|worker_processes" /usr/local/kong/nginx.conf; ls -l /usr/local/kong/logs/' >"$OUT/nginx-conf.txt" 2>&1
req logsunbuf 1 "$J"
req logsbuf 1 "$J"
sleep 4
echo '--- client time and bytes (nop = no plugin)'
for r in nop ok hang e500 dns refused blackhole; do
  for i in 1 2 3 4 5; do req "$r" "$i" "$J"; done
  for i in 6 7 8 9 10; do req "$r" "$i" "$S"; done
  echo "$r two requests on one connection: $(curl -s -m 40 -X POST -d "$J" -H 'content-type: application/json' \
    -o /dev/null -w '[%{http_code} %{time_total} newconn=%{num_connects}] ' "$URL/$r" "$URL/$r")"
done | tee "$OUT/timing.txt"
echo '--- full queue (max_entries=3, batch 1, stub answers after 3 s)'
for i in 1 2 3 4 5 6 7 8 9 10; do req full "$i" "$J"; done
echo '--- throw and TLS'
req throw 1 "$J"
req tls1 1 "$J"
req pubeu 1 "$J"
req pubus 1 "$J"
echo '--- waiting 110 s for retries to finish'
sleep 110
docker logs "$KONG" >"$OUT/A-kong.log" 2>&1

echo '=== B1: docker stop -t 30 while entries wait in a 30 s coalescing window ==='
start_kong || exit 1
for i in 101 102 103; do req coal "$i" "$J"; done
sleep 1
t0=$(date +%s); docker stop -t 30 "$KONG" >/dev/null; t1=$(date +%s)
echo "stop took $((t1 - t0)) s exit=$(docker inspect "$KONG" --format '{{.State.ExitCode}}')"
docker logs "$KONG" >"$OUT/B1-kong.log" 2>&1
docker logs "$STUB" 2>&1 | grep -E 'seqs=10[123]'

echo '=== B2: kong reload while a batch is retrying (max_retry_time=20) ==='
start_kong || exit 1
for i in 201 202 203; do req reload "$i" "$J"; done
sleep 2
echo "reload at $(date +%s)"
docker exec "$KONG" kong reload
sleep 5
echo '--- processes 5 s after reload'; docker top "$KONG" -o pid,ppid,etime,cmd 2>&1
req reload 204 "$J"
sleep 150
echo '--- processes 155 s after reload'; docker top "$KONG" -o pid,ppid,etime,cmd 2>&1
docker logs "$KONG" >"$OUT/B2-kong.log" 2>&1
docker logs "$STUB" 2>&1 | grep -E 'seqs=20[1234]' >"$OUT/B2-stub.txt"

echo '=== B3: docker stop (10 s grace) while Langfuse hangs ==='
start_kong || exit 1
for i in 301 302 303; do req stop "$i" "$J"; done
sleep 1
t0=$(date +%s); docker stop -t 10 "$KONG" >/dev/null; t1=$(date +%s)
echo "stop took $((t1 - t0)) s exit=$(docker inspect "$KONG" --format '{{.State.ExitCode}}')"
docker logs "$KONG" >"$OUT/B3-kong.log" 2>&1
docker logs "$STUB" 2>&1 | grep -E 'seqs=30[123]'

tls_case() { # label, extra docker args
  local label=$1; shift
  echo "=== $label ==="
  start_kong "$@" || return 1
  req tls1 1 "$J"; req tls2 1 "$J"; req tlswrong 1 "$J"
  sleep 6
  docker logs "$KONG" 2>&1 | grep -E 'T15Q-SENT|T15Q-SENDFAIL|certificate|handshake' | tee "$OUT/$label.log" | cut -c1-260
  docker exec "$KONG" grep -E 'lua_ssl' /usr/local/kong/nginx-kong.conf
}
tls_case C1-default
tls_case C2-trusted-depth1 -e KONG_LUA_SSL_TRUSTED_CERTIFICATE=system,/probe/certs/root.pem
tls_case C3-trusted-depth3 -e KONG_LUA_SSL_TRUSTED_CERTIFICATE=system,/probe/certs/root.pem -e KONG_LUA_SSL_VERIFY_DEPTH=3

docker logs "$STUB" >"$OUT/stub.log" 2>&1

echo '=== summary of A ==='
for m in T15Q-PROMPT-MARKER T15Q-REPLY-MARKER T15Q-RECORD-SECRET T15Q-STUB-ERROR-BODY T15Q-SK-MARKER; do
  echo "$m: $(cat "$OUT"/*-kong.log | grep -c "$m") lines in Kong logs"
done
echo '--- lines with a marker (first 300 chars)'
cat "$OUT"/*-kong.log | grep -E 'T15Q-(PROMPT|REPLY|STUB-ERROR|SK)-|T15Q-RECORD-SECRET' | cut -c1-600
echo '--- log level probe'
grep -E 'T15Q-(LOGPHASE|NGXTIMER|HANDLER)|T15Q-ENQ q=logs' "$OUT/A-kong.log" | cut -c1-220
echo '--- full queue'
grep -E 'q=full|queue full:|queue full,|capacity|DROPCOUNT|resumed' "$OUT/A-kong.log" | cut -c1-260
grep -E '/lf/slow' "$OUT/stub.log"
echo '--- public TLS'
grep -E 'q=pub' "$OUT/A-kong.log" | cut -c1-300
echo PROBE-DONE
