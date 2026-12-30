#!/usr/bin/env bash
# Fourth probe: do the body-buffering warnings write the query string? Run: bash probe4.sh > probe4.out 2>&1
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
IMG=e2t5-cfg-img
NET=e2t5-cfg-net
PY="python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14"
cleanup() {
  docker rm -f e2t5-cfg-kong e2t5-cfg-stub >/dev/null 2>&1
  docker network rm "$NET" >/dev/null 2>&1
  docker image rm "$IMG" >/dev/null 2>&1
}
trap cleanup EXIT
cleanup
docker build -q -t "$IMG" "$HERE"
docker network create --internal "$NET" >/dev/null
docker run -d --name e2t5-cfg-stub --network "$NET" --network-alias openai-stub -v "$HERE/stub.py:/stub.py:ro" "$PY" python -u /stub.py >/dev/null
docker run -d --name e2t5-cfg-kong --network "$NET" --network-alias kong -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key -e OPENAI_UPSTREAM_URL=http://openai-stub:8080 "$IMG" >/dev/null
sleep 8
docker exec e2t5-cfg-stub python -c '
import http.client, json
body = json.dumps({"input": "a" * 1500000})
for path in ("/llm/answer?probe=secret789chat", "/llm/embeddings?probe=secret789emb"):
    c = http.client.HTTPConnection("kong", 8000, timeout=20)
    c.request("POST", path, body, {"apikey": "demo-kong-llm-key", "Content-Type": "application/json"})
    print(path, c.getresponse().status)
' 2>&1
sleep 2
echo "--- warn and error lines that name a request or a temporary file"
docker logs e2t5-cfg-kong 2>&1 | grep -e temporary -e secret789 -e '\[error\]' | cut -c1-600
echo "lines with secret789: $(docker logs e2t5-cfg-kong 2>&1 | grep -c secret789)"
cleanup
docker ps -a --filter name=e2t5-cfg- --format '{{.Names}}'
docker network ls --filter name=e2t5-cfg- --format '{{.Name}}'
echo "done"
