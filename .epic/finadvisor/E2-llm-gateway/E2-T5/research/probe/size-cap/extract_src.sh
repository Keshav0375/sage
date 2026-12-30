#!/usr/bin/env bash
# Copies the Kong 3.9.5 source files used by the size-cap research out of the local image.
set -euo pipefail
OUT="$(cd "$(dirname "$0")" && pwd)/src"
K=/usr/local/share/lua/5.1/kong
NAME=e2t5-size-src
mkdir -p "$OUT"
docker rm -f "$NAME" >/dev/null 2>&1 || true
docker create --name "$NAME" kong:3.9.5 >/dev/null
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true' EXIT
for f in plugins/request-size-limiting/handler.lua plugins/request-size-limiting/schema.lua \
  templates/nginx_kong.lua templates/kong_defaults.lua pdk/request.lua \
  llm/plugin/ctx.lua llm/plugin/shared-filters/parse-request.lua \
  llm/plugin/shared-filters/normalize-request.lua plugins/ai-proxy/handler.lua \
  llm/plugin/base.lua llm/schemas/init.lua error_handlers.lua; do
  docker cp "$NAME:$K/$f" "$OUT/$(echo "$f" | tr / _)" || echo "MISSING $f"
done
docker image inspect -f '{{index .RepoDigests 0}}' kong:3.9.5
ls -l "$OUT"
