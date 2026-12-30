#!/usr/bin/env bash
# Third probe: which lines the container logs when the upstream fails. Run: bash probe3.sh > probe3.out 2>&1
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
docker run -d --name e2t5-cfg-kong --network "$NET" --network-alias kong -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key -e OPENAI_UPSTREAM_URL=http://openai-stub:9 "$IMG" >/dev/null
sleep 8
docker exec e2t5-cfg-stub python -c '
import http.client
for path in ("/llm/answer?probe=secret456chat", "/llm/embeddings?probe=secret456emb"):
    c = http.client.HTTPConnection("kong", 8000, timeout=20)
    c.request("POST", path, "{\"input\":\"hi\"}", {"apikey": "demo-kong-llm-key", "Content-Type": "application/json"})
    print(path, c.getresponse().status)
' 2>&1
sleep 3
echo "--- KONG env seen: error log settings"
docker exec e2t5-cfg-kong sh -c 'grep -n error_log /usr/local/kong/nginx.conf /usr/local/kong/nginx-kong.conf; ls -l /usr/local/kong/logs'
echo "--- every log line after start that is not a start notice"
docker logs e2t5-cfg-kong 2>&1 | grep -v -e globalpatches -e 'start worker process' -e '\[notice\] 1#0' | tail -30 | cut -c1-700
echo "lines with secret456: $(docker logs e2t5-cfg-kong 2>&1 | grep -c secret456)"
cleanup
docker ps -a --filter name=e2t5-cfg- --format '{{.Names}}'
docker network ls --filter name=e2t5-cfg- --format '{{.Name}}'
echo "done"
