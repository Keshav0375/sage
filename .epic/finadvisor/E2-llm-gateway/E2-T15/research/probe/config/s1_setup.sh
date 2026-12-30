#!/usr/bin/env bash
# Extracts Kong 3.9.5 sources from the image, builds the probe image, measures the plugin path.
set -u
cd "$(dirname "$0")"
BASE=kong:3.9.5@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
mkdir -p out src
docker rm -f fa-t15c-src >/dev/null 2>&1
docker create --name fa-t15c-src $BASE >/dev/null
L=/usr/local/share/lua/5.1/kong
docker cp fa-t15c-src:/docker-entrypoint.sh src/docker-entrypoint.sh || docker cp fa-t15c-src:/entrypoint.sh src/docker-entrypoint.sh
for d in conf_loader pdk vaults templates db cmd plugins/ai-proxy llm globalpatches.lua; do
  mkdir -p "src/$(dirname $d)"; rm -rf "src/$d"; docker cp "fa-t15c-src:$L/$d" "src/$d" 2>&1
done
docker rm -f fa-t15c-src >/dev/null
docker image inspect $BASE --format '{{json .Config.Env}} user={{.Config.User}} entry={{json .Config.Entrypoint}}' >out/base_inspect.txt 2>&1
ls -l kong kong/plugins/langfuse-tracer >out/host_modes.txt
docker build -t fa-t15c-img kong >out/build.log 2>&1; echo "build rc=$?" >>out/build.log
{
  docker run --rm --entrypoint sh fa-t15c-img -c 'id; ls -ld /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer; ls -l /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer; cat /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer/schema.lua >/dev/null && echo readable; command -v awk; ls -l $(command -v awk); readlink -f $(command -v awk); readlink -f /bin/sh'
} >out/path.txt 2>&1
# chmod variants of COPY
for v in files0644 dir0644 nochmod; do
  rm -rf "var/$v"; mkdir -p "var/$v"; cp -R kong/plugins "var/$v/plugins"
  case $v in
    files0644) line='COPY --chmod=0644 plugins/langfuse-tracer/handler.lua plugins/langfuse-tracer/schema.lua /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer/' ;;
    dir0644) line='COPY --chmod=0644 plugins/langfuse-tracer /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer' ;;
    nochmod) line='COPY plugins/langfuse-tracer /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer'; chmod 600 var/$v/plugins/langfuse-tracer/*.lua ;;
  esac
  printf 'FROM %s\n%s\n' "$BASE" "$line" >"var/$v/Dockerfile"
  { echo "== $v: $line"; docker build -q -t fa-t15c-var "var/$v" 2>&1
    docker run --rm -e KONG_PLUGINS=bundled,langfuse-tracer -e KONG_DATABASE=off -v "$PWD/vault.yml:/tmp/v.yml:ro" --entrypoint sh fa-t15c-var -c 'ls -ld /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer; ls -l /usr/local/share/lua/5.1/kong/plugins/langfuse-tracer; kong config parse /tmp/v.yml 2>&1 | tail -n 4'
  } >"out/chmod_$v.txt" 2>&1
  docker rmi -f fa-t15c-var >/dev/null 2>&1
done
# KONG_LUA_PACKAGE_PATH alternative
{ docker run --rm -e KONG_PLUGINS=bundled,langfuse-tracer -e KONG_DATABASE=off -e 'KONG_LUA_PACKAGE_PATH=/probe/?.lua;;' -v "$PWD/vault.yml:/tmp/v.yml:ro" -v "$PWD/kong/plugins:/probe/kong/plugins:ro" --entrypoint sh $BASE -c 'kong config parse /tmp/v.yml 2>&1 | tail -n 4'; } >out/lua_package_path.txt 2>&1
# parse as check_kong.sh:73-75 does: env from the image only
for offline in false true; do
  for lf in off on; do
    extra=(); [ $lf = on ] && extra=(-e LANGFUSE_HOST=https://langfuse.example -e LANGFUSE_PUBLIC_KEY=demo-lf-public -e LANGFUSE_SECRET_KEY=demo-lf-secret)
    { echo "== offline=$offline langfuse=$lf"
      docker run --rm --entrypoint sh -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key -e KONG_LLM_API_KEY_NEXT=demo-kong-llm-next-key -e KONG_OFFLINE_ROUTE_ENABLED=$offline ${extra[@]+"${extra[@]}"} fa-t15c-img -c '/opt/kong/entrypoint.sh render /tmp/k.yml && kong config parse /tmp/k.yml; echo rc=$?; grep -c langfuse-tracer /tmp/k.yml; grep langfuse-tracer /tmp/k.yml' 2>&1
    } >>out/parse.txt
  done
done
{ echo "== control: KONG_PLUGINS=bundled"; docker run --rm --entrypoint sh -e KONG_PLUGINS=bundled -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key fa-t15c-img -c '/opt/kong/entrypoint.sh render /tmp/k.yml && kong config parse /tmp/k.yml' 2>&1 | tail -n 6; } >>out/parse.txt
echo done
