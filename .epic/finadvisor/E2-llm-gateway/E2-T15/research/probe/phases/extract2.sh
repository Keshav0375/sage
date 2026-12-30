#!/usr/bin/env bash
# The priority sort, and the nginx build facts behind the header-line limit.
set -u
C="$(cd "$(dirname "$0")" && pwd)"
IMG=kong:3.9.5@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
docker rm -f fa-t15p-src >/dev/null 2>&1
docker create --name fa-t15p-src "$IMG" >/dev/null || exit 1
docker cp fa-t15p-src:/usr/local/share/lua/5.1/kong/db/dao/plugins.lua "$C/src/db_dao_plugins.lua" && echo ok-dao
docker rm -f fa-t15p-src >/dev/null 2>&1
docker run --rm --name fa-t15p-ngx --entrypoint sh "$IMG" -c '/usr/local/openresty/nginx/sbin/nginx -v 2>&1
  for w in "max_headers" "client sent too many header lines"; do printf "%s: " "$w"; grep -ac "$w" /usr/local/openresty/nginx/sbin/nginx; done'
echo "left: $(docker ps -a --filter name=fa-t15p- --format '{{.Names}}')"
