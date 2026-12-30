#!/usr/bin/env bash
# Probe of the candidate kong/ files. Demo keys only, internal network (no egress), no host ports.
# Run: bash probe.sh > probe.out 2>&1
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
W="$HERE/work"
IMG=e2t5-cfg-img
NET=e2t5-cfg-net
PY="python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14"
OK=demo-openai-api-key
CK=demo-kong-llm-key
NK=demo-kong-llm-key-next
KEYS=(-e "OPENAI_API_KEY=$OK" -e "KONG_LLM_API_KEY=$CK" -e OPENAI_UPSTREAM_URL=http://openai-stub:8080)

h() { echo; echo "=== $* ==="; }
count() { echo "lines with $1: $(docker logs e2t5-cfg-kong 2>&1 | grep -c -- "$1")"; }
cleanup() {
  docker rm -f e2t5-cfg-kong e2t5-cfg-stub e2t5-cfg-client e2t5-cfg-one >/dev/null 2>&1
  docker network rm "$NET" >/dev/null 2>&1
  docker image rm "$IMG" >/dev/null 2>&1
  rm -rf "$W"
}
trap cleanup EXIT
cleanup
mkdir -p "$W"

h "build (native) and linux/arm64"
docker build -q -t "$IMG" "$HERE"
echo "[exit $?]"
docker buildx build -q --platform linux/arm64 "$HERE" 2>&1
echo "[exit $?]"
docker image inspect "$IMG" --format 'User={{.Config.User}} Entrypoint={{json .Config.Entrypoint}} Cmd={{json .Config.Cmd}} Healthcheck={{json .Config.Healthcheck.Test}} StopSignal={{.Config.StopSignal}}'

h "render on the host with sh ($(sh --version 2>&1 | head -1))"
render() { # label, env assignments...
  local label="$1"
  shift
  rm -f "$W/r.yml"
  env -i PATH="$PATH" "$@" sh "$HERE/entrypoint.sh" render "$W/r.yml" 2>"$W/err"
  local rc=$?
  local info="no file"
  [ -f "$W/r.yml" ] && info="$(python3 -I -c 'import json,sys
c=json.load(open(sys.argv[1]))
print("services=%s creds=%d" % ([s["name"][4:] for s in c["services"]], len(c["consumers"][0]["keyauth_credentials"])))' "$W/r.yml" 2>&1) mode=$(stat -f %Lp "$W/r.yml" 2>/dev/null || stat -c %a "$W/r.yml") leftover_placeholders=$(grep -c '__' "$W/r.yml")"
  echo "[$label] exit=$rc stderr='$(cat "$W/err")' $info"
}
G=(OPENAI_API_KEY=$OK KONG_LLM_API_KEY=$CK)
render defaults "${G[@]}"
render offline-true "${G[@]}" KONG_OFFLINE_ROUTE_ENABLED=true
render offline-TRUE "${G[@]}" KONG_OFFLINE_ROUTE_ENABLED=TRUE
render next "${G[@]}" KONG_LLM_API_KEY_NEXT=$NK
render next-equal "${G[@]}" KONG_LLM_API_KEY_NEXT=$CK
render next-spaces "${G[@]}" "KONG_LLM_API_KEY_NEXT=   "
render next-bad "${G[@]}" "KONG_LLM_API_KEY_NEXT=a|b"
render next-placeholder "${G[@]}" KONG_LLM_API_KEY_NEXT=REPLACE_ME
render upstream "${G[@]}" OPENAI_UPSTREAM_URL=http://openai-stub:8080
render upstream-bad "${G[@]}" 'OPENAI_UPSTREAM_URL=http://x/v1&y'
render upstream-noscheme "${G[@]}" OPENAI_UPSTREAM_URL=openai-stub:8080
render no-openai KONG_LLM_API_KEY=$CK
render openai-spaces "OPENAI_API_KEY=   " KONG_LLM_API_KEY=$CK
render openai-placeholder OPENAI_API_KEY=REPLACE_ME KONG_LLM_API_KEY=$CK
render consumer-blank OPENAI_API_KEY=$OK KONG_LLM_API_KEY=
render openai-newline "OPENAI_API_KEY=abc
def" KONG_LLM_API_KEY=$CK
render openai-nonascii "OPENAI_API_KEY=abé" KONG_LLM_API_KEY=$CK
render consumer-quote OPENAI_API_KEY=$OK 'KONG_LLM_API_KEY=a"b'
render rate-bad "${G[@]}" KONG_LLM_RATE_LIMIT_PER_MINUTE=6e3
render model-bad "${G[@]}" 'EMBED_MODEL=a b'

h "render in the image (dash)"
for extra in "KONG_LLM_API_KEY_NEXT=$NK" "KONG_LLM_API_KEY_NEXT=a&b" "OPENAI_API_KEY=REPLACE_ME"; do
  echo "[$extra]"
  docker run --rm --name e2t5-cfg-one --network none "${KEYS[@]}" -e "$extra" "$IMG" render /tmp/k.yml
  echo "[exit $?]"
done
echo "[bad argument]"
docker run --rm --name e2t5-cfg-one --network none "${KEYS[@]}" "$IMG" bogus
echo "[exit $?]"

inimg() { # docker env args..., then the script as the last argument
  local script="${@: -1}"
  docker run --rm --name e2t5-cfg-one --network none "${@:1:$#-1}" --entrypoint sh "$IMG" -c "$script" 2>&1
  echo "[exit $?]"
}

h "kong config parse per variant (no FA_OPENAI_AUTH in env)"
for off in false true; do
  for up in http://openai-stub:8080 ""; do
    echo "[offline=$off upstream='$up']"
    inimg -e OPENAI_API_KEY=$OK -e KONG_LLM_API_KEY=$CK -e KONG_LLM_API_KEY_NEXT=$NK -e KONG_OFFLINE_ROUTE_ENABLED=$off -e OPENAI_UPSTREAM_URL=$up \
      '/opt/kong/entrypoint.sh render /tmp/k.yml && ls -ln /tmp/k.yml && kong config parse /tmp/k.yml'
  done
done

h "what a parse error prints (grep -c counts lines that hold a key)"
for case in \
  "duplicate-consumer-key|s/$NK/$CK/" \
  "unknown-field-in-credential|s/{\"key\": \"$CK\"}/{\"key\": \"$CK\", \"bogus\": 1}/" \
  "unknown-field-in-request-transformer|s/\"remove\": {\"headers\": \[\"Authorization\"/\"bogus\": 1, &/" \
  "bad-header-name|s/Authorization:Bearer/Auth orization:Bearer/" \
  "key-not-a-string|s/\"$CK\"}/[\"$CK\"]}/" \
  "syntax-unterminated-quote|s/$CK\"}/$CK}/" \
  "syntax-missing-comma|s/\"Authorization:Bearer $OK\",/\"Authorization:Bearer $OK\"/" \
  "header-value-bad-template|s/$OK/$OK \$(/"; do
  echo "[${case%%|*}]"
  inimg -e OPENAI_API_KEY=$OK -e KONG_LLM_API_KEY=$CK -e KONG_LLM_API_KEY_NEXT=$NK -e "SEDX=${case#*|}" \
    '/opt/kong/entrypoint.sh render /tmp/k.yml && sed "$SEDX" /tmp/k.yml >/tmp/bad.yml && { kong config parse /tmp/bad.yml 2>&1; echo "parse exit $?"; }' >"$W/p.txt"
  head -c 900 "$W/p.txt"
  echo
  echo "lines with the OpenAI key: $(grep -c -- "$OK" "$W/p.txt"); lines with the consumer key: $(grep -c -- "$CK" "$W/p.txt")"
done

h "start: stub, client, kong"
docker network create --internal "$NET" >/dev/null
docker run -d --name e2t5-cfg-stub --network "$NET" --network-alias openai-stub -v "$HERE/stub.py:/stub.py:ro" "$PY" python -u /stub.py >/dev/null
docker run -d --name e2t5-cfg-client --network "$NET" -v "$HERE/client.py:/client.py:ro" "$PY" sleep 600 >/dev/null
client() { docker exec e2t5-cfg-client python /client.py "$1" 2>&1; }
ready() {
  for _ in $(seq 1 60); do
    docker exec e2t5-cfg-client python -c 'import urllib.request as u; u.urlopen("http://kong:8100/status/ready", timeout=1)' >/dev/null 2>&1 && return 0
    sleep 0.5
  done
  echo "NOT READY"
  docker logs e2t5-cfg-kong 2>&1 | tail -20
}
kong() { # docker args, the image is added here
  docker rm -f e2t5-cfg-kong >/dev/null 2>&1
  docker run -d --name e2t5-cfg-kong --network "$NET" --network-alias kong "$@" >/dev/null
  ready
}

h "A. candidate, offline off, no next key"
kong "${KEYS[@]}" "$IMG"
client main
docker exec e2t5-cfg-kong kong health
echo "[kong health exit $?]"
sleep 12
docker inspect -f 'docker health status={{.State.Health.Status}}' e2t5-cfg-kong
docker exec e2t5-cfg-kong sh -c 'id; ls -ln /tmp/kong.yml; echo "files under /usr/local/kong or /tmp holding the OpenAI key:"; grep -rl demo-openai-api-key /usr/local/kong /tmp 2>/dev/null; echo "holding the consumer key:"; grep -rl demo-kong-llm-key /usr/local/kong /tmp 2>/dev/null; true'
count "$OK"
count "$CK"
count secret123
echo "--- docker logs (first 30 lines)"
docker logs e2t5-cfg-kong 2>&1 | head -30

h "A2. upstream down with a query string"
docker stop -t 1 e2t5-cfg-stub >/dev/null
client down
sleep 1
count secret456
count "$OK"
count "$CK"
docker logs e2t5-cfg-kong 2>&1 | grep secret456 | cut -c1-600
docker start e2t5-cfg-stub >/dev/null

h "A3. same with KONG_LOG_LEVEL=crit"
kong "${KEYS[@]}" -e KONG_LOG_LEVEL=crit "$IMG"
docker stop -t 1 e2t5-cfg-stub >/dev/null
client down
sleep 1
count secret456
docker start e2t5-cfg-stub >/dev/null

h "B. offline on, next key set"
kong "${KEYS[@]}" -e KONG_OFFLINE_ROUTE_ENABLED=true -e KONG_LLM_API_KEY_NEXT=$NK "$IMG"
client keys

h "C. KONG_LOG_LEVEL=debug: do the logs hold a key"
kong "${KEYS[@]}" -e KONG_LOG_LEVEL=debug -e KONG_LLM_API_KEY_NEXT=$NK "$IMG"
client few
client main >/dev/null
sleep 2
echo "log lines: $(docker logs e2t5-cfg-kong 2>&1 | wc -l)"
count "$OK"
count "$CK"
docker logs e2t5-cfg-kong 2>&1 | grep -e "$OK" -e "$CK" | cut -c1-300 | head -10

h "D. embeddings without request-transformer, then with Accept-Encoding identity"
env -i PATH="$PATH" OPENAI_API_KEY=$OK KONG_LLM_API_KEY=$CK OPENAI_UPSTREAM_URL=http://openai-stub:8080 sh "$HERE/entrypoint.sh" render "$W/base.yml"
sed '/Accept-Encoding:gzip/d' "$W/base.yml" >"$W/none.yml"
sed 's/Accept-Encoding:gzip/Accept-Encoding:identity/' "$W/base.yml" >"$W/identity.yml"
chmod 644 "$W/none.yml" "$W/identity.yml"
for v in none identity; do
  echo "[$v]"
  kong -v "$W/$v.yml:/cfg/k.yml:ro" -e KONG_DECLARATIVE_CONFIG=/cfg/k.yml -e "FA_OPENAI_AUTH=Bearer $OK" --entrypoint /docker-entrypoint.sh "$IMG" kong docker-start
  client encodings
done

h "E. a config that fails at start: what the container logs"
docker rm -f e2t5-cfg-kong >/dev/null 2>&1
sed "s/{\"key\": \"$CK\"}/{\"key\": \"$CK\", \"bogus\": 1}/" "$W/base.yml" >"$W/bad.yml"
chmod 644 "$W/bad.yml"
docker run --rm --name e2t5-cfg-one --network none -v "$W/bad.yml:/cfg/k.yml:ro" -e KONG_DECLARATIVE_CONFIG=/cfg/k.yml --entrypoint /docker-entrypoint.sh "$IMG" kong docker-start >"$W/start.txt" 2>&1
echo "[exit $?]"
head -c 900 "$W/start.txt"
echo
echo "lines with the OpenAI key: $(grep -c -- "$OK" "$W/start.txt"); consumer key: $(grep -c -- "$CK" "$W/start.txt")"

h "cleanup"
cleanup
docker ps -a --filter name=e2t5-cfg- --format '{{.Names}}'
docker network ls --filter name=e2t5-cfg- --format '{{.Name}}'
echo "done"
