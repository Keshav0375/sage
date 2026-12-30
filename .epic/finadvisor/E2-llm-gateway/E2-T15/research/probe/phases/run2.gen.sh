#!/usr/bin/env bash
# E2-T15 phases probe. Throwaway containers fa-t15p-*, demo keys only, everything removed at the end.
set -u
C="$(cd "$(dirname "$0")" && pwd)"
WT=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T15
PY=python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
IMG=fa-t15p-img
NET=fa-t15p-net
KONG=fa-t15p-kong
STUB=fa-t15p-stub
OUT="$C/out2"
mkdir -p "$OUT"

cleanup() {
  docker rm -f "$KONG" "$STUB" >/dev/null 2>&1
  docker network rm "$NET" >/dev/null 2>&1
  docker image rm "$IMG" >/dev/null 2>&1
}
cleanup

python3 -I "$C/make_build.py" "$WT" "$C/build" || exit 1
cp "$WT/tests/kong/stub_openai.py" "$C/stub/stub_openai.py"
docker build -q -t "$IMG" "$C/build" >/dev/null || exit 1
docker network create --internal "$NET" >/dev/null || exit 1
docker run -d --name "$STUB" --network "$NET" --network-alias openai-stub -v "$C/stub:/stub:ro" "$PY" \
  python -u /stub/probe_stub.py >/dev/null || exit 1

start_kong() { # rate
  docker rm -f "$KONG" >/dev/null 2>&1
  docker run -d --name "$KONG" --network "$NET" --network-alias kong \
    -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key \
    -e OPENAI_UPSTREAM_URL=http://openai-stub:8080 -e KONG_LOG_LEVEL=info \
    -e "KONG_LLM_RATE_LIMIT_PER_MINUTE=$1" "$IMG" >/dev/null || exit 1
  for _ in $(seq 1 60); do
    docker exec "$STUB" python -c 'import urllib.request as u; u.urlopen("http://kong:8100/status/ready", timeout=1)' >/dev/null 2>&1 && { sleep 3; return 0; }
    sleep 0.5
  done
  echo "KONG NOT READY"; docker logs "$KONG" 2>&1 | tail -n 30; cleanup; exit 1
}

start_kong 100000
docker exec "$STUB" python /stub/client.py main >"$OUT/client-main.txt" 2>&1
sleep 2
docker logs "$KONG" >"$OUT/kong-main.log" 2>&1
docker cp "$C/errors.lua" "$KONG:/tmp/errors.lua"
docker exec "$KONG" resty /tmp/errors.lua >"$OUT/errors.txt" 2>&1

docker exec "$STUB" python /stub/client2.py >"$OUT/client-extra.txt" 2>&1
sleep 2
docker logs "$KONG" >"$OUT/kong-main.log" 2>&1
start_kong 1
docker exec "$STUB" python /stub/client.py rate >"$OUT/client-rate.txt" 2>&1
sleep 2
docker logs "$KONG" >"$OUT/kong-rate.log" 2>&1

# one line per probe record, without the nginx tail of the line
for n in main rate; do
  grep -o 't15p .*' "$OUT/kong-$n.log" | sed -E 's/ (while|client:) .*$//; s/, client: .*$//' >"$OUT/probe-$n.txt"
done
{
  for w in MARKER_PROMPT_7f3a MARKER_REPLY_9c2b MARKER_HDR_55aa demo-openai-api-key demo-kong-llm-key; do
    echo "$w: $(cat "$OUT"/kong-*.log | grep -c -- "$w")"
  done
  echo "log lines: $(cat "$OUT"/kong-*.log | wc -l)"
  echo "--- error and warn lines"
  cat "$OUT"/kong-*.log | grep -E '\[(error|crit|alert|emerg|warn)\]' | sed -E 's/^[0-9\/: ]+//' | cut -c1-420
} >"$OUT/markers.txt"

cleanup
echo "left containers: $(docker ps -a --filter name=fa-t15p- --format '{{.Names}}')"
echo "left networks: $(docker network ls --filter name=fa-t15p- --format '{{.Name}}')"
echo "left images: $(docker images --filter reference='fa-t15p*' --format '{{.Repository}}')"
wc -l "$OUT"/*
