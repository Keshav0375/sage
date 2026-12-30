#!/usr/bin/env bash
set -u
cd "$(dirname "$0")"
HERE=$PWD
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T15
R=$HERE/root
mkdir -p out var
# 1. reword the host message, then run the new tests against it
sed -i.bak 's|LANGFUSE_HOST is not https://host\[:port\]; |LANGFUSE_HOST is missing, REPLACE_ME or not an https URL of a host and port only; |' kong/entrypoint.sh && rm kong/entrypoint.sh.bak
grep -n 'LANGFUSE_HOST is' kong/entrypoint.sh >out/message.txt
docker build -t fa-t15c-img kong >out/build2.log 2>&1
rm -rf "$R/kong" "$R/tests/kong"; cp -R kong "$R/kong"; cp -R "$W/tests/kong" "$R/tests/kong"; rm -rf "$R/tests/kong/__pycache__"
cp "$W/.env.example" "$R/.env.example"
python3 -I patch_tests.py "$R/tests/kong/test_render.py"
(cd "$R" && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v tests/kong/test_render.py) >out/test_render_new.txt 2>&1
(cd "$R" && PYTHONDONTWRITEBYTECODE=1 RUNTIME=0 bash -c 'mkdir -p tests/compose && cp '"$W"'/tests/compose/check_compose.sh tests/compose/ && env -u OPENAI_API_KEY -u KONG_LLM_API_KEY -u LANGFUSE_HOST -u LANGFUSE_PUBLIC_KEY -u LANGFUSE_SECRET_KEY RUNTIME=0 COMPOSE_PROJECT_NAME=fa-t15c-static bash tests/compose/check_compose.sh') >out/check_compose_static.txt 2>&1
echo "rc=$?" >>out/check_compose_static.txt
# 2. vault values, returned as the response body by a probe handler (no log needed)
cat >var/handler_exit.lua <<'EOF'
local Probe = { PRIORITY = 1, VERSION = "0.0.0" }
local function describe(v)
  if v == nil then return "nil" end
  if type(v) ~= "string" then return type(v) end
  return "string len=" .. #v
end
function Probe:access(conf)
  return kong.response.exit(200, "public=" .. describe(conf.public_key) .. " secret=" .. describe(conf.secret_key) .. "\n")
end
return Probe
EOF
sed 's/public_key = { type = "string",/public_key = { type = "string", required = true,/' kong/plugins/langfuse-tracer/schema.lua >var/schema_required.lua
P=/usr/local/share/lua/5.1/kong/plugins/langfuse-tracer
: >out/vault_values.txt
run() { # label schema docker-env...
  local label=$1 schema=$2; shift 2
  docker rm -f fa-t15c-v >/dev/null 2>&1
  docker run -d --name fa-t15c-v -p 127.0.0.1::8000 -v "$PWD/vault.yml:/tmp/v.yml:ro" -v "$schema:$P/schema.lua:ro" -v "$PWD/var/handler_exit.lua:$P/handler.lua:ro" -e KONG_DECLARATIVE_CONFIG=/tmp/v.yml "$@" --entrypoint /docker-entrypoint.sh fa-t15c-img kong docker-start >/dev/null
  sleep 6
  port=$(docker port fa-t15c-v 8000/tcp 2>/dev/null | head -n1 | sed 's/.*://')
  a=$(curl -s "http://127.0.0.1:${port:-1}/x"); sleep 70; b=$(curl -s "http://127.0.0.1:${port:-1}/x")
  logs=$(docker logs fa-t15c-v 2>&1)
  echo "$label | first: $a | after 70 s: $b | notice_lines=$(printf '%s\n' "$logs" | grep -c '\[notice\].*unable to resolve') warn_lines=$(printf '%s\n' "$logs" | grep -cE '\[(warn|error)\].*(reference|secret|vault)') marker_hits=$(printf '%s\n' "$logs" | grep -c fa-t15c-marker)" >>out/vault_values.txt
  printf '%s\n' "$logs" | grep -E '\[(warn|error)\].*(reference|secret|vault)' | head -n 3 | cut -c1-300 >>out/vault_values.txt
  docker rm -f fa-t15c-v >/dev/null 2>&1
}
S="$PWD/kong/plugins/langfuse-tracer/schema.lua"
run set "$S" -e LANGFUSE_PUBLIC_KEY=fa-t15c-marker-pk -e LANGFUSE_SECRET_KEY=fa-t15c-marker-sk-longer
run unset "$S"
run empty "$S" -e LANGFUSE_PUBLIC_KEY= -e LANGFUSE_SECRET_KEY=
run replaceme "$S" -e LANGFUSE_PUBLIC_KEY=REPLACE_ME -e LANGFUSE_SECRET_KEY=REPLACE_ME
run unset_public_required "$PWD/var/schema_required.lua"
# 3. naive sed with the real placeholder name, BSD sed here and GNU sed in the image
cat >var/naive.sh <<'EOF'
printf '{"h": "__H__", "k": "__KONG_LLM_API_KEY__"}\n' >/tmp/naive.tmpl
NL='
'
for c in 'path:https://x/api' 'query:https://x?a=1' 'quote:https://x"y' 'backslash:https://x\y' 'pipe:https://x|y' 'ampersand:https://x&y' "newline:https://x${NL}y" 'dunder:https://__KONG_LLM_API_KEY__'; do
  label=${c%%:*}; value=${c#*:}
  out=$(sed -e "s|__H__|$value|g" -e "s|__KONG_LLM_API_KEY__|demo-kong-llm-key|g" /tmp/naive.tmpl 2>&1); rc=$?
  printf '%s rc=%s out=%s\n' "$label" "$rc" "$(printf '%s' "$out" | tr '\n' ' ')"
done
EOF
{ echo "== host sed"; bash var/naive.sh; echo "== image sed"; docker run --rm -v "$PWD/var/naive.sh:/tmp/naive.sh:ro" --entrypoint sh fa-t15c-img /tmp/naive.sh; } >out/naive2.txt 2>&1
# 4. the _FILE form of proxy_error_log with a value nginx accepts
printf '/dev/stderr debug;#' >var/elog
docker rm -f fa-t15c-d >/dev/null 2>&1
docker run -d --name fa-t15c-d -p 127.0.0.1::8000 -v "$PWD/var/min.yml:/tmp/v.yml:ro" -v "$PWD/var/elog:/tmp/elog:ro" -e KONG_DECLARATIVE_CONFIG=/tmp/v.yml -e KONG_PROXY_ERROR_LOG_FILE=/tmp/elog --entrypoint /docker-entrypoint.sh fa-t15c-img kong docker-start >/dev/null
sleep 6
port=$(docker port fa-t15c-d 8000/tcp 2>/dev/null | head -n1 | sed 's/.*://')
curl -s -o /dev/null "http://127.0.0.1:${port:-1}/x"; sleep 1
echo "KONG_PROXY_ERROR_LOG_FILE running=$(docker inspect -f '{{.State.Running}}' fa-t15c-d) debug_lines=$(docker logs fa-t15c-d 2>&1 | grep -c '\[debug\]')" >out/file_form.txt
docker rm -f fa-t15c-d >/dev/null 2>&1
docker rmi -f fa-t15c-img >/dev/null 2>&1
{ docker ps -a --format '{{.Names}}' | grep fa-t15c; docker images --format '{{.Repository}}:{{.Tag}}' | grep fa-t15c; docker network ls --format '{{.Name}}' | grep fa-t15c; docker volume ls -q | grep fa-t15c; } >out/leftovers.txt 2>&1
echo done
