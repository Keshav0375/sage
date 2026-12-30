#!/bin/sh
# usage: sh run.sh macos | linux | kong    (raw output lands beside this script)
# Demo keys only; the probe Kong points its upstream at a closed port, so nothing reaches OpenAI.
# The worktree is only read.
P=$(cd "$(dirname "$0")" && pwd)
S=/Users/keshav/Projects/sage
WT=$S/context/.runtime/sde/worktrees/E2-T6
DEPS="httpx==0.28.1 httpcore==1.0.9 h11==0.16.0 anyio==4.16.0 uvloop==0.22.1"
IMG=python:3.12-slim

# In the worktree's poetry environment; exit 3 means "still running, ask again".
host() {
  while :; do
    "/Users/keshav/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-lCjtSTVp-py3.12/bin/python" "$P/probe.py" "$@"
    rc=$?
    [ "$rc" -eq 3 ] || return "$rc"
  done
}

inside() { # $1 = extra docker args, rest = probe args
  net=$1
  shift
  docker run --rm $net -v "$P:/probe:ro" "$IMG" sh -c \
    "pip install -q --root-user-action=ignore --disable-pip-version-check $DEPS && python -I /probe/probe.py $*"
}

case "$1" in
  macos) host >"$P/probe-macos.out" 2>&1 ;;
  linux) inside "" >"$P/probe-linux.out" 2>&1 ;;
  kong)
    {
      docker version --format 'docker {{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}'
      docker build -q -t fa-probe-kong "$WT/kong"
      docker rm -f fa-probe-kong >/dev/null 2>&1
      docker network create fa-probe-net >/dev/null 2>&1
      docker run -d --name fa-probe-kong --network fa-probe-net -p 127.0.0.1::8000 \
        -e OPENAI_API_KEY=demo-openai-api-key -e KONG_LLM_API_KEY=demo-kong-llm-key \
        -e OPENAI_UPSTREAM_URL=http://127.0.0.1:9 fa-probe-kong
      port=$(docker port fa-probe-kong 8000/tcp | head -1 | sed 's/.*://')
      i=0
      until curl -s -o /dev/null "http://127.0.0.1:$port/"; do
        i=$((i + 1))
        [ "$i" -lt 60 ] || break
        sleep 1
      done
      echo "=== from the macOS host through the published port $port"
      host kong "http://127.0.0.1:$port/llm/answer"
      echo "=== from a Linux container on the same docker network"
      inside "--network fa-probe-net" kong http://fa-probe-kong:8000/llm/answer
      echo "=== kong log tail"
      docker logs --tail 15 fa-probe-kong
      docker rm -f fa-probe-kong
      docker network rm fa-probe-net
    } >"$P/probe-kong.out" 2>&1
    ;;
  *) echo "usage: run.sh macos|linux|kong" >&2 && exit 2 ;;
esac
echo "$1 done, exit $?"
