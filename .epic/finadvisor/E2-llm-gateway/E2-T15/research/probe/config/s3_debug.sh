#!/usr/bin/env bash
# Which variables really switch on the debug log (our entrypoint bypassed), then the D17 refusal.
set -u
cd "$(dirname "$0")"
mkdir -p out var
printf 'debug' >var/level
cat >var/min.yml <<'EOF'
{"_format_version": "3.0", "services": [{"name": "s", "url": "http://127.0.0.1:1", "retries": 0, "routes": [{"name": "r", "paths": ["/x"]}]}]}
EOF
hole() { # label docker-args...
  local label=$1; shift
  docker rm -f fa-t15c-d >/dev/null 2>&1
  docker run -d --name fa-t15c-d -p 127.0.0.1::8000 -v "$PWD/var/min.yml:/tmp/v.yml:ro" -v "$PWD/var/level:/tmp/level:ro" -e KONG_DECLARATIVE_CONFIG=/tmp/v.yml "$@" --entrypoint /docker-entrypoint.sh fa-t15c-img kong docker-start >/dev/null 2>&1
  sleep 6
  port=$(docker port fa-t15c-d 8000/tcp 2>/dev/null | head -n1 | sed 's/.*://')
  code=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:${port:-1}/x")
  sleep 1
  running=$(docker inspect -f '{{.State.Running}}' fa-t15c-d)
  logs=$(docker logs fa-t15c-d 2>&1)
  err=$(docker exec fa-t15c-d sh -c 'cat /usr/local/kong/logs/error.log 2>/dev/null | grep -c "\[debug\]"' 2>/dev/null)
  conf=$(docker exec fa-t15c-d sh -c 'grep -rh "error_log" /usr/local/kong/*.conf 2>/dev/null | sed "s/^ *//" | grep -i debug' 2>/dev/null | sort | uniq -c)
  echo "$label | running=$running status=$code debug_lines_stderr=$(printf '%s\n' "$logs" | grep -c '\[debug\]') debug_lines_errorlog=${err:-?}" >>out/holes.txt
  [ -z "$conf" ] || printf '    nginx: %s\n' "$conf" >>out/holes.txt
  [ "$running" = true ] || printf '%s\n' "$logs" | tail -n 3 | cut -c1-300 | sed 's/^/    log: /' >>out/holes.txt
  docker rm -f fa-t15c-d >/dev/null 2>&1
}
: >out/holes.txt
hole control
hole 'KONG_LOG_LEVEL=debug (positive control)' -e KONG_LOG_LEVEL=debug
hole 'KONG_LOG_LEVEL_FILE' -e KONG_LOG_LEVEL_FILE=/tmp/level
hole 'KONG_LOG_LEVEL + _FILE' -e KONG_LOG_LEVEL=notice -e KONG_LOG_LEVEL_FILE=/tmp/level
hole 'KONG_log_level=debug' -e KONG_log_level=debug
hole 'kong_log_level=debug' -e kong_log_level=debug
hole 'KONG_NGINX_PROXY_ERROR_LOG' -e 'KONG_NGINX_PROXY_ERROR_LOG=/dev/stderr debug'
hole 'KONG_nginx_proxy_error_log' -e 'KONG_nginx_proxy_error_log=/dev/stderr debug'
hole 'KONG_Nginx_Proxy_Error_Log' -e 'KONG_Nginx_Proxy_Error_Log=/dev/stderr debug'
hole 'KONG_NGINX_HTTP_ERROR_LOG' -e 'KONG_NGINX_HTTP_ERROR_LOG=/dev/stderr debug'
hole 'KONG_NGINX_MAIN_ERROR_LOG' -e 'KONG_NGINX_MAIN_ERROR_LOG=/dev/stderr debug'
hole 'KONG_NGINX_STATUS_ERROR_LOG' -e 'KONG_NGINX_STATUS_ERROR_LOG=/dev/stderr debug'
hole 'KONG_NGINX_LOCATION_ERROR_LOG=stderr debug' -e 'KONG_NGINX_LOCATION_ERROR_LOG=/dev/stderr debug'
hole 'KONG_PROXY_ERROR_LOG=stderr debug' -e 'KONG_PROXY_ERROR_LOG=/dev/stderr debug'
hole 'KONG_PROXY_ERROR_LOG=stderr debug;#' -e 'KONG_PROXY_ERROR_LOG=/dev/stderr debug;#'
hole 'KONG_proxy_error_log=stderr debug;#' -e 'KONG_proxy_error_log=/dev/stderr debug;#'
hole 'KONG_STATUS_ERROR_LOG=stderr debug;#' -e 'KONG_STATUS_ERROR_LOG=/dev/stderr debug;#'
printf '/dev/stderr debug' >var/elog
hole 'KONG_NGINX_PROXY_ERROR_LOG_FILE' -v "$PWD/var/elog:/tmp/elog:ro" -e KONG_NGINX_PROXY_ERROR_LOG_FILE=/tmp/elog
hole 'KONG_PROXY_ERROR_LOG_FILE' -v "$PWD/var/elog:/tmp/elog:ro" -e KONG_PROXY_ERROR_LOG_FILE=/tmp/elog
hole 'injection by another directive' -e 'KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m; error_log /dev/stderr debug'

# The refusal of the scratch entrypoint: under sh, dash and in the real image.
refuse() { # label env-assignments...
  local label=$1; shift
  local sh rc
  for sh in /bin/sh /bin/dash; do
    [ -x $sh ] || continue
    rm -f var/r.yml
    msg=$(env -i PATH="$PATH" OPENAI_API_KEY=demo-openai-api-key KONG_LLM_API_KEY=demo-kong-llm-key "$@" $sh kong/entrypoint.sh render var/r.yml 2>&1); rc=$?
    echo "$sh | $label | rc=$rc out=$([ -f var/r.yml ] && echo written || echo none) | $(printf '%s\n' "$msg" | grep -v 'Langfuse export is off')" >>out/refuse.txt
  done
  local args=() a
  for a in "$@"; do args+=(-e "$a"); done
  msg=$(docker run --rm -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key ${args[@]+"${args[@]}"} --entrypoint /opt/kong/entrypoint.sh fa-t15c-img render /tmp/r.yml 2>&1); rc=$?
  echo "image | $label | rc=$rc | $(printf '%s\n' "$msg" | grep -v 'Langfuse export is off')" >>out/refuse.txt
}
: >out/refuse.txt
refuse none
refuse own-exact 'KONG_NGINX_LOCATION_ERROR_LOG=logs/error.log crit'
refuse own-changed 'KONG_NGINX_LOCATION_ERROR_LOG=/dev/stderr debug'
refuse own-trailing-space 'KONG_NGINX_LOCATION_ERROR_LOG=logs/error.log crit '
refuse own-empty 'KONG_NGINX_LOCATION_ERROR_LOG='
refuse own-newline "KONG_NGINX_LOCATION_ERROR_LOG=logs/error.log crit
x"
refuse level-file 'KONG_LOG_LEVEL_FILE=/tmp/level'
refuse level-file-empty 'KONG_LOG_LEVEL_FILE='
refuse proxy 'KONG_NGINX_PROXY_ERROR_LOG=/dev/stderr debug'
refuse http 'KONG_NGINX_HTTP_ERROR_LOG=x'
refuse main-lower 'KONG_nginx_main_error_log=x'
refuse mixed 'KONG_Nginx_Proxy_Error_Log=x'
refuse kong-proxy 'KONG_PROXY_ERROR_LOG=/dev/stderr debug;#'
refuse file-form 'KONG_NGINX_PROXY_ERROR_LOG_FILE=/tmp/x'
refuse multiline-value "KONG_NGINX_PROXY_ERROR_LOG=a
b"
refuse fake-name-in-value "OTHER=a
KONG_NGINX_PROXY_ERROR_LOG=debug"
refuse access-log-ok 'KONG_PROXY_ACCESS_LOG=off'
refuse level-debug 'KONG_LOG_LEVEL=debug'
# A name line can be faked by a value in `env` output; show it for the record.
env -i PATH="$PATH" "OTHER=a
KONG_X_ERROR_LOG=debug" sh -c "env | sed -n 's/^\([^=]*\)=.*/\1/p'" >out/env_listing.txt 2>&1
# Start mode in the real image: our own ENV passes and Kong gets healthy; a refused name stops it.
{
  docker rm -f fa-t15c-s >/dev/null 2>&1
  docker run -d --name fa-t15c-s -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key fa-t15c-img >/dev/null
  sleep 7; echo "own env: running=$(docker inspect -f '{{.State.Running}}' fa-t15c-s) health=$(docker exec fa-t15c-s kong health 2>&1 | tail -n1)"
  docker rm -f fa-t15c-s >/dev/null
  docker run --rm -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key -e 'KONG_NGINX_PROXY_ERROR_LOG=/dev/stderr debug' fa-t15c-img; echo "refused start rc=$?"
} >out/start_d17.txt 2>&1
echo done
