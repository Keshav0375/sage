#!/usr/bin/env bash
# Second probe: error log with a query string, file modes, debug guard, 429, cross-platform build.
# Run: bash probe2.sh > probe2.out 2>&1
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
IMG=e2t5-cfg-img
NET=e2t5-cfg-net
PY="python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14"
KEYS=(-e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key)

h() { echo; echo "=== $* ==="; }
cleanup() {
  docker rm -f e2t5-cfg-kong e2t5-cfg-stub e2t5-cfg-one >/dev/null 2>&1
  docker network rm "$NET" >/dev/null 2>&1
  docker image rm "$IMG" >/dev/null 2>&1
}
trap cleanup EXIT
cleanup

h "build native, then linux/amd64 on an arm64 host (no RUN step, so no emulation is used)"
docker build -q -t "$IMG" "$HERE"
echo "[exit $?]"
docker buildx build -q --platform linux/amd64 "$HERE" 2>&1
echo "[exit $?]"

docker network create --internal "$NET" >/dev/null
docker run -d --name e2t5-cfg-stub --network "$NET" --network-alias openai-stub -v "$HERE/stub.py:/stub.py:ro" "$PY" python -u /stub.py >/dev/null
kong() {
  docker rm -f e2t5-cfg-kong >/dev/null 2>&1
  docker run -d --name e2t5-cfg-kong --network "$NET" --network-alias kong "$@" "$IMG" >/dev/null
  for _ in $(seq 1 60); do
    docker exec e2t5-cfg-stub python -c 'import urllib.request as u; u.urlopen("http://kong:8100/status/ready", timeout=1)' >/dev/null 2>&1 && return 0
    sleep 0.5
  done
  echo "NOT READY"
  docker logs e2t5-cfg-kong 2>&1 | tail -20
}
post() { # path, number of calls; prints status and retry-after
  docker exec e2t5-cfg-stub python -c '
import http.client, sys
for _ in range(int(sys.argv[2])):
    c = http.client.HTTPConnection("kong", 8000, timeout=20)
    c.request("POST", sys.argv[1], "{\"input\":\"hi\"}", {"apikey": "demo-kong-llm-key", "Content-Type": "application/json"})
    r = c.getresponse()
    print(sys.argv[1], r.status, "retry-after=%s" % r.headers.get("Retry-After"), r.read()[:80] if r.status >= 400 else b"")
' "$1" "$2" 2>&1
}

for level in notice crit; do
  h "upstream refuses the connection, query string, KONG_LOG_LEVEL=$level"
  kong "${KEYS[@]}" -e OPENAI_UPSTREAM_URL=http://openai-stub:9 -e KONG_LOG_LEVEL=$level
  post "/llm/answer?probe=secret456chat" 1
  post "/llm/embeddings?probe=secret456emb" 1
  sleep 1
  echo "lines with secret456: $(docker logs e2t5-cfg-kong 2>&1 | grep -c secret456)"
  docker logs e2t5-cfg-kong 2>&1 | grep secret456 | cut -c1-500
  echo "lines with a key: $(docker logs e2t5-cfg-kong 2>&1 | grep -c -e demo-openai-api-key -e demo-kong-llm-key)"
done

h "file modes of the two files that hold the keys"
kong "${KEYS[@]}" -e OPENAI_UPSTREAM_URL=http://openai-stub:8080
docker exec e2t5-cfg-kong sh -c 'ls -ldn /tmp/kong.yml /usr/local/kong /usr/local/kong/dbless.lmdb /usr/local/kong/dbless.lmdb/data.mdb; grep -c . /usr/local/kong/.kong_env; grep -ic -e demo-openai -e demo-kong /usr/local/kong/.kong_env'
echo "restart of the same container (the old /tmp/kong.yml is there):"
docker restart -t 5 e2t5-cfg-kong >/dev/null
sleep 6
docker inspect -f 'running={{.State.Running}}' e2t5-cfg-kong
post /llm/answer 1

h "rate limit 2 per minute"
kong "${KEYS[@]}" -e OPENAI_UPSTREAM_URL=http://openai-stub:8080 -e KONG_LLM_RATE_LIMIT_PER_MINUTE=2
post /llm/answer 3
post /llm/degrade 1

h "debug guard"
docker run --rm --name e2t5-cfg-one --network none "${KEYS[@]}" -e KONG_LOG_LEVEL=debug "$IMG" 2>&1
echo "[exit $?]"

h "cleanup"
cleanup
docker ps -a --filter name=e2t5-cfg- --format '{{.Names}}'
docker network ls --filter name=e2t5-cfg- --format '{{.Name}}'
echo "done"
