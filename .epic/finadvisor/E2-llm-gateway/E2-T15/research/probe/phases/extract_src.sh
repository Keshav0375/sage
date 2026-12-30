#!/usr/bin/env bash
# Copies the Kong sources this research relies on out of the pinned image into ./src.
set -u
C="$(cd "$(dirname "$0")" && pwd)"
IMG=kong:3.9.5@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
R=/usr/local/share/lua/5.1/kong
mkdir -p "$C/src"
docker rm -f fa-t15p-src >/dev/null 2>&1
docker create --name fa-t15p-src "$IMG" >/dev/null || exit 1
for f in init.lua global.lua runloop/handler.lua runloop/plugins_iterator.lua \
  pdk/request.lua pdk/response.lua pdk/service/request.lua pdk/log.lua pdk/private/phases.lua pdk/ctx.lua \
  tools/gzip.lua tools/rand.lua tools/string.lua tools/cjson.lua tools/table.lua \
  error_handlers.lua templates/nginx_kong.lua plugins/ai-proxy/handler.lua \
  llm/plugin/base.lua llm/plugin/ctx.lua llm/plugin/shared-filters/parse-request.lua \
  llm/plugin/shared-filters/normalize-response-header.lua llm/plugin/shared-filters/normalize-json-response.lua \
  llm/plugin/shared-filters/parse-json-response.lua llm/plugin/shared-filters/parse-sse-chunk.lua \
  llm/plugin/shared-filters/normalize-sse-chunk.lua llm/plugin/shared-filters/enable-buffering.lua \
  llm/plugin/shared-filters/serialize-analytics.lua llm/plugin/shared-filters/normalize-request.lua \
  llm/drivers/openai.lua llm/drivers/shared.lua llm/schemas/init.lua \
  observability/tracing/propagation/extractors/w3c.lua observability/tracing/propagation/extractors/_base.lua \
  observability/tracing/propagation/utils.lua; do
  out="$C/src/$(echo "${f%.lua}" | tr / _).lua"
  docker cp "fa-t15p-src:$R/$f" "$out" >/dev/null 2>&1 && echo "ok $f" || echo "MISSING $f"
done
docker run --rm --name fa-t15p-ls --entrypoint sh "$IMG" -c "ls $R/tools $R/pdk $R/llm/plugin/shared-filters $R/plugins/ai-proxy" >"$C/src/listing.txt" 2>&1
docker rm -f fa-t15p-src >/dev/null 2>&1
echo "left: $(docker ps -a --filter name=fa-t15p- --format '{{.Names}}')"
