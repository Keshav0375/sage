#!/usr/bin/env bash
# What Kong 3.9.5 sends home, and whether off stops it. Run: bash reports.sh > reports.out 2>&1
S=reports
. "$(dirname "$0")/lib.sh"
SINK="$P-sink"
cleanup_all() {
  docker rm -f "$SINK" >/dev/null 2>&1
  cleanup
}
trap cleanup_all EXIT
setup
L=/usr/local/share/lua/5.1/kong
mkdir -p "$C/src"
for f in constants.lua tools/system.lua router/utils.lua runloop/handler.lua; do
  docker run --rm --name "$P-src" --network none --entrypoint cat "$IMG" "$L/$f" >"$C/src/$(echo "$f" | tr / _)"
done
h "report address in the image"
grep -n -A6 'REPORTS = {' "$C/src/constants.lua"
PORT=$(grep -A6 'REPORTS = {' "$C/src/constants.lua" | grep STATS_TLS_PORT | head -n 1 | tr -dc 0-9)
echo "port=$PORT"

docker volume create "$VOL" >/dev/null
docker run --rm --name "$P-gen" --network none -v "$VOL:/tls" -w /tls "$PY" sh -ec '
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=sink -keyout sink.key -out sink.crt 2>/dev/null'
docker run -d --name "$SINK" --network "$NET" --network-alias kong-hf.konghq.com \
  -v "$VOL:/tls:ro" -v "$C/sink.py:/sink.py:ro" "$PY" python -u /sink.py "$PORT" >/dev/null
start_stub

docker run --rm --name "$P-src" --network none --entrypoint cat "$IMG" "$L/reports.lua" >"$W/reports.orig.lua"
sed 's/^local PING_INTERVAL = 3600$/local PING_INTERVAL = 10/' "$W/reports.orig.lua" >"$W/reports.lua"
chmod 644 "$W/reports.lua"
h "the only edit for this probe (ping every 10 s instead of 3600 s)"
diff "$W/reports.orig.lua" "$W/reports.lua"
FAST="$W/reports.lua:$L/reports.lua:ro"

traffic() {
  for route in answer embeddings; do
    docker exec "$STUB" python -c 'import sys,urllib.request as u; r=u.Request("http://kong:8000/llm/%s?probe=secret123" % sys.argv[1], data=b"{\"model\":\"text-embedding-3-small\",\"input\":\"hi\"}", headers={"apikey":"demo-kong-llm-key","Content-Type":"application/json"}); print(sys.argv[1], u.urlopen(r).status)' "$route"
  done
}
run() { # label, kong args
  local label="$1" before
  shift
  h "$label"
  before=$(docker logs "$SINK" 2>&1 | wc -l)
  start_kong "$label" -e OPENAI_UPSTREAM_URL=http://openai-stub:8080 "$@" || return
  traffic
  sleep 35
  echo "what the sink saw:"
  docker logs "$SINK" 2>&1 | tail -n +"$((before + 1))"
  echo "(end)"
}
run unmodified-default
run fast-ping-default -v "$FAST"
run fast-ping-off -v "$FAST" -e KONG_ANONYMOUS_REPORTS=off

h "counts in everything the sink received"
docker logs "$SINK" >"$LOGS/reports-sink.log" 2>&1
for word in secret123 "$OK" "$CK" "$NK" llm-stub openai-stub /llm/; do
  echo "$word: $(grep -c -- "$word" "$LOGS/reports-sink.log")"
done
counts
h "cleanup"
cleanup_all
docker ps -a --filter "name=$P-" --format '{{.Names}}'
docker network ls --filter "name=$P-" --format '{{.Name}}'
docker volume ls --filter "name=$P-" --format '{{.Name}}'
echo done
