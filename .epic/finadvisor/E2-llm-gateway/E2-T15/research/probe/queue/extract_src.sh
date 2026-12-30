#!/usr/bin/env bash
# Copies the Kong 3.9.5 queue/exporter/TLS sources out of the pinned image.
# Run: bash extract_src.sh > extract_src.out 2>&1
C="$(cd "$(dirname "$0")" && pwd)"
IMG=kong:3.9.5@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
rm -rf "$C/src"
mkdir -p "$C/src"
docker run --rm --name fa-t15q-src --network none --user root --entrypoint sh "$IMG" -c '
cd /usr/local/share/lua/5.1 || exit 1
tar -cf - kong/tools/queue.lua kong/tools/queue_schema.lua kong/plugins/opentelemetry kong/plugins/http-log \
  resty/http.lua resty/http_connect.lua kong/pdk/log.lua kong/globalpatches.lua kong/conf_loader \
  kong/templates/nginx.lua kong/templates/nginx_kong.lua kong/templates/kong_defaults.lua \
  kong/db/schema/typedefs.lua resty/timerng 2>/dev/null
' | tar -xf - -C "$C/src"
docker image inspect "$IMG" --format '{{json .Config.Env}}' >"$C/src/image-env.json"
cd "$C/src" || exit 1
find . -type f | sort | xargs wc -l
echo '--- lua_ssl / tlsverify grep'
docker run --rm --name fa-t15q-src --network none --entrypoint sh "$IMG" -c '
cd /usr/local/share/lua/5.1
grep -rnE "lua_ssl_trusted_certificate|lua_ssl_verify_depth|tls_certificate_verify|lua_ssl_protocols" kong/templates kong/conf_loader kong/globalpatches.lua kong/pdk kong/init.lua
echo "--- resty.http verify"
grep -nE "ssl_verify|sslhandshake" resty/http.lua resty/http_connect.lua
echo "--- kong tools using queue"
grep -rln "kong.tools.queue" kong
ls -l /etc/ssl/certs/ca-certificates.crt
'
docker ps -a --filter name=fa-t15q- --format '{{.Names}}'
