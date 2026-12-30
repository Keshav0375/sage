#!/usr/bin/env bash
# Copies the Kong 3.9.5 report sources out of the image. Run: bash extract_src.sh > extract_src.out 2>&1
C="$(cd "$(dirname "$0")" && pwd)"
IMG=kong:3.9.5@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
L=/usr/local/share/lua/5.1/kong
mkdir -p "$C/src"
for f in reports.lua init.lua templates/kong_defaults.lua conf_loader/init.lua; do
  docker run --rm --name e2t5-all-src --network none --entrypoint cat "$IMG" "$L/$f" >"$C/src/$(echo "$f" | tr / _)"
  echo "$f exit=$?"
done
docker run --rm --name e2t5-all-src --network none --entrypoint sh "$IMG" -c \
  "cd $L && grep -rnE 'anonymous_reports|kong\.reports|konghq\.com|reports\.(send|add|toggle|log|init)' ." >"$C/src/reports-grep.txt"
docker image inspect "$IMG" --format '{{json .Config.Env}}' >"$C/src/image-env.json"
wc -l "$C"/src/*
