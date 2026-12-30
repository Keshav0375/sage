# shellcheck shell=bash
# Shared helpers of the combined probe. The caller sets S (short name), then sources this file.
C="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WT=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T5
STUB_SRC="$WT/backend/scripts/spikes/s_k1/stub_openai.py"
PY=python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
CURLIMG=curlimages/curl:latest
OK=demo-openai-api-key
CK=demo-kong-llm-key
NK=demo-kong-next-key
P="e2t5-all-$S"
IMG="$P-img"
NET="$P-net"
VOL="$P-tls"
STUB="$P-stub"
KONG="$P-kong"
CURL="$P-curl"
W="$C/work-$S"
LOGS="$C/logs"
LABEL=

h() { echo; echo "=== $* ==="; }

save_logs() {
  if [ -n "$LABEL" ]; then
    docker logs "$KONG" >"$LOGS/$S-$LABEL.log" 2>&1
    LABEL=
  fi
}

cleanup() {
  save_logs
  docker rm -f "$KONG" "$STUB" "$CURL" >/dev/null 2>&1
  docker network rm "$NET" >/dev/null 2>&1
  docker volume rm "$VOL" >/dev/null 2>&1
  docker image rm "$IMG" >/dev/null 2>&1
  rm -rf "$W"
}

setup() {
  cleanup
  mkdir -p "$W/stub" "$LOGS"
  rm -f "$LOGS/$S-"*.log
  docker build -q -t "$IMG" "$C" || exit 1
  docker network create --internal "$NET" >/dev/null || exit 1
  python3 -I "$C/gzip_patch.py" "$STUB_SRC" "$W/stub/stub_openai.py" || exit 1
  cp "$C/probe_stub.py" "$C/gzclient.py" "$W/stub/"
}

start_stub() { # extra docker args
  docker rm -f "$STUB" >/dev/null 2>&1
  docker run -d --name "$STUB" --network "$NET" --network-alias openai-stub --network-alias openai-wrong \
    -v "$W/stub:/stub:ro" "$@" "$PY" python -u /stub/probe_stub.py >/dev/null
  sleep 2
}

start_curl() {
  docker run -d --name "$CURL" --network "$NET" -v "$W:/w:ro" --entrypoint sleep "$CURLIMG" 3600 >/dev/null
  docker exec "$CURL" curl --version | head -n 1
}

start_kong() { # label, extra docker args
  save_logs
  LABEL="$1"
  shift
  docker rm -f "$KONG" >/dev/null 2>&1
  echo "\$ docker run -d -e OPENAI_API_KEY -e KONG_LLM_API_KEY -e KONG_LLM_API_KEY_NEXT $* $IMG"
  docker run -d --name "$KONG" --network "$NET" --network-alias kong \
    -e "OPENAI_API_KEY=$OK" -e "KONG_LLM_API_KEY=$CK" -e "KONG_LLM_API_KEY_NEXT=$NK" "$@" "$IMG" >/dev/null
  for _ in $(seq 1 60); do
    docker exec "$STUB" python -c 'import urllib.request as u; u.urlopen("http://kong:8100/status/ready", timeout=1)' >/dev/null 2>&1 && {
      sleep 3
      return 0
    }
    sleep 0.5
  done
  echo "KONG NOT READY"
  docker logs "$KONG" 2>&1 | tail -n 20
  return 1
}

stub_reset() {
  docker exec "$STUB" python -c 'import urllib.request as u; u.urlopen(u.Request("http://127.0.0.1:8080/__requests", method="DELETE"))'
}

stub_count() {
  docker exec "$STUB" python -c 'import base64,json,urllib.request as u; r=json.load(u.urlopen("http://127.0.0.1:8080/__requests")); print("stub_requests=%d body_bytes=%s" % (len(r), [len(base64.b64decode(x["body_b64"])) for x in r]))'
}

req() { # title, curl args (the URL last)
  local title="$1" before
  shift
  stub_reset
  before=$(docker logs "$KONG" 2>&1 | wc -l)
  echo
  echo "--- $title"
  echo "\$ curl $*"
  docker exec "$CURL" curl -sS -v -o /dev/null --max-time 90 --expect100-timeout 20 \
    -w 'status=%{http_code} uploaded=%{size_upload}\n' "$@" 2>&1 |
    grep -E '^(> (POST|GET|Expect|Transfer-Encoding|Content-Length)|< HTTP|status=|curl:)'
  sleep 1.5
  stub_count
  echo "new kong log lines (uncut):"
  docker logs "$KONG" 2>&1 | tail -n +"$((before + 1))"
  echo "(end)"
}

bodies() {
  python3 -I - "$W" <<'PYEOF'
import sys

out = sys.argv[1]
cap = 1048576
kinds = {
    "chat": '{"model":"gpt-6.1-terra","messages":[{"role":"user","content":"%s"}]}',
    "emb": '{"model":"text-embedding-3-small","input":"%s"}',
}
for kind, template in kinds.items():
    for name, size in (("small", 200), ("cap", cap), ("over", cap + 1)):
        body = template % ("a" * (size - len(template % "")))
        assert len(body) == size
        with open("%s/%s_%s.json" % (out, kind, name), "w") as handle:
            handle.write(body)
PYEOF
}

counts() {
  save_logs
  h "counts of lines over the saved kong logs of this script ($S)"
  ls "$LOGS/$S-"*.log
  for word in secret123 "$OK" "$CK" "$NK"; do
    echo "$word: $(cat "$LOGS/$S-"*.log | grep -c -- "$word")"
  done
}
