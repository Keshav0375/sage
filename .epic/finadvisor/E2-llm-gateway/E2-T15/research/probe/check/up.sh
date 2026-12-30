#!/bin/sh
# research-check probe. Internal network: no route out, so api.openai.com cannot be reached.
set -eu
C=$(cd "$(dirname "$0")" && pwd)
PY=python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
docker network create --internal fa-t15k-net >/dev/null
docker run -d --name fa-t15k-openai --network fa-t15k-net -v "$C/stub:/stub:ro" $PY python -u /stub/stub_openai.py >/dev/null
docker run -d --name fa-t15k-lf --network fa-t15k-net -v "$C/stub:/stub:ro" $PY python -u /stub/stub_lf.py >/dev/null
docker run -d --name fa-t15k-kong --network fa-t15k-net \
  -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key -e KONG_LOG_LEVEL=info \
  -e OPENAI_UPSTREAM_URL=http://fa-t15k-openai:8080 -e KONG_NGINX_WORKER_PROCESSES=1 \
  -e LANGFUSE_HOST=http://fa-t15k-lf:8090 -e LANGFUSE_PUBLIC_KEY=demo-langfuse-public -e LANGFUSE_SECRET_KEY=demo-langfuse-secret \
  fa-t15k-kong:probe >/dev/null
for i in $(seq 1 60); do docker exec fa-t15k-kong kong health >/dev/null 2>&1 && break; sleep 1; done
sleep 2
docker run --rm --name fa-t15k-client --network fa-t15k-net -v "$C/stub:/stub:ro" $PY python -u /stub/client.py
