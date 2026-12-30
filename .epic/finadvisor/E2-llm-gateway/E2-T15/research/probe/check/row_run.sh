set -eu
S=$1; TAG=$2
PY=python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
kong() { docker run -d --name fa-t15k-kong --network fa-t15k-net -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key -e KONG_LOG_LEVEL=info -e OPENAI_UPSTREAM_URL=http://fa-t15k-openai:8080 -e KONG_NGINX_WORKER_PROCESSES=1 -e LANGFUSE_HOST=$1 -e LANGFUSE_PUBLIC_KEY=demo-langfuse-public -e LANGFUSE_SECRET_KEY=demo-langfuse-secret $TAG >/dev/null
  for i in $(seq 1 60); do docker exec fa-t15k-kong kong health >/dev/null 2>&1 && break; sleep 1; done; sleep 2; }
run() { docker run --rm --name fa-t15k-client --network fa-t15k-net -v "$S/stub:/stub:ro" $PY python -u /stub/row.py $1; }
gone() { docker stop -t 2 "$@" >/dev/null; docker container rm "$@" >/dev/null; }
docker network create --internal fa-t15k-net >/dev/null
docker run -d --name fa-t15k-openai --network fa-t15k-net -v "$S/stub:/stub:ro" $PY python -u /stub/stub_openai.py >/dev/null
docker run -d --name fa-t15k-lf --network fa-t15k-net -v "$S/stub:/stub:ro" $PY python -u /stub/stub_lf.py >/dev/null
kong http://fa-t15k-lf:8090; run a
echo "status_401 drop lines: $(docker logs fa-t15k-kong 2>&1 | grep -c 'langfuse_drop reason=status_401')"
gone fa-t15k-kong
kong http://fa-t15k-lf:9; run b
gone fa-t15k-kong fa-t15k-openai fa-t15k-lf; docker network rm fa-t15k-net >/dev/null
