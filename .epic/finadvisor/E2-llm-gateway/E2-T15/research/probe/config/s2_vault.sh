#!/usr/bin/env bash
# How Kong 3.9.5 treats {vault://env/...} on an unset, empty, placeholder or set variable.
set -u
cd "$(dirname "$0")"
mkdir -p out var
sed 's/public_key = { type = "string",/public_key = { type = "string", required = true,/' kong/plugins/langfuse-tracer/schema.lua >var/schema_required.lua
SCHEMA=/usr/local/share/lua/5.1/kong/plugins/langfuse-tracer/schema.lua
run() { # label schema docker-env...
  local label=$1 schema=$2; shift 2
  docker rm -f fa-t15c-v >/dev/null 2>&1
  { echo "== $label"
    echo "-- config parse"
    docker run --rm -v "$PWD/vault.yml:/tmp/v.yml:ro" -v "$schema:$SCHEMA:ro" "$@" --entrypoint sh fa-t15c-img -c 'kong config parse /tmp/v.yml 2>&1; echo rc=$?' | tail -n 8
    docker run -d --name fa-t15c-v -p 127.0.0.1::8000 -v "$PWD/vault.yml:/tmp/v.yml:ro" -v "$schema:$SCHEMA:ro" -e KONG_DECLARATIVE_CONFIG=/tmp/v.yml "$@" --entrypoint /docker-entrypoint.sh fa-t15c-img kong docker-start >/dev/null
    sleep 6
    echo "running=$(docker inspect -f '{{.State.Running}}' fa-t15c-v)"
    port=$(docker port fa-t15c-v 8000/tcp 2>/dev/null | head -n1 | sed 's/.*://')
    for i in 1 2; do curl -s -o /dev/null -w "request status=%{http_code}\n" "http://127.0.0.1:${port:-1}/x"; sleep 2; done
    echo "-- matching log lines"
    docker logs fa-t15c-v 2>&1 | grep -Ei 'fa-probe|vault|reference|resolve|secret|\[error\]|\[emerg\]|\[warn\]' | cut -c1-420
    echo "-- marker hits in the log: $(docker logs fa-t15c-v 2>&1 | grep -c 'fa-t15c-marker')"
  } >"out/vault_$label.txt" 2>&1
  docker rm -f fa-t15c-v >/dev/null 2>&1
}
S="$PWD/kong/plugins/langfuse-tracer/schema.lua"
run set "$S" -e LANGFUSE_PUBLIC_KEY=fa-t15c-marker-pk -e LANGFUSE_SECRET_KEY=fa-t15c-marker-sk-longer
run unset "$S"
run empty "$S" -e LANGFUSE_PUBLIC_KEY= -e LANGFUSE_SECRET_KEY=
run replaceme "$S" -e LANGFUSE_PUBLIC_KEY=REPLACE_ME -e LANGFUSE_SECRET_KEY=REPLACE_ME
run unset_required "$PWD/var/schema_required.lua"
run empty_required "$PWD/var/schema_required.lua" -e LANGFUSE_PUBLIC_KEY= -e LANGFUSE_SECRET_KEY=
echo done
