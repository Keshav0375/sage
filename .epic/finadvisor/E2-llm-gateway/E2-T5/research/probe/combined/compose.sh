#!/usr/bin/env bash
# Compose questions on a scratch copy. Run: bash compose.sh > compose.out 2>&1
S=compose
. "$(dirname "$0")/lib.sh"
PROJECT="$P"
# env -i: an exported real key must never reach the scratch stack (shell beats --env-file).
dc() { # env file name, compose args
  local f="$1"
  shift
  env -i PATH="$PATH" HOME="$HOME" ${DOCKER_HOST:+DOCKER_HOST="$DOCKER_HOST"} \
    docker compose -p "$PROJECT" -f "$W/docker-compose.yml" --env-file "$W/$f.env" "$@"
}
done_all() {
  [ -f "$W/next_set.env" ] && dc next_set down -v --rmi local >/dev/null 2>&1
  docker image rm "$PROJECT-kong" >/dev/null 2>&1
  rm -rf "$W"
}
trap done_all EXIT
done_all
mkdir -p "$W/backend" "$LOGS"
python3 -I "$C/compose_scratch.py" "$WT/docker-compose.yml" "$C" >"$W/docker-compose.yml" || exit 1
sed -e 's/=REPLACE_ME/=demo-value/' "$WT/.env.example" |
  grep -vE '^(OPENAI_API_KEY|KONG_|OPENAI_UPSTREAM_URL)' >"$W/base.env"
mk() { # name, extra lines
  local name="$1"
  shift
  { cat "$W/base.env"; printf '%s\n' "$@"; } >"$W/$name.env"
}
O="OPENAI_API_KEY=$OK"
K="KONG_LLM_API_KEY=$CK"
U=OPENAI_UPSTREAM_URL=http://openai-stub:9
mk next_set "$O" "$K" "$U" "KONG_LLM_API_KEY_NEXT=$NK"
mk next_empty "$O" "$K" "$U" "KONG_LLM_API_KEY_NEXT="
mk next_absent "$O" "$K" "$U"
mk no_openai "$K" "$U"
mk empty_openai "OPENAI_API_KEY=" "$K" "$U"
docker compose version

h "Q1 build-only service in compose config"
echo "\$ docker compose config | grep image:"
dc next_set config | grep -n 'image:'
echo "\$ docker compose config --format json (kong service keys)"
dc next_set config --format json | python3 -I -c 'import json,sys; s=json.load(sys.stdin)["services"]["kong"]; print(sorted(s), "image" in s)'
echo "\$ docker compose config --images"
dc next_set config --images

h "Q2 up postgres does not build or start kong"
echo "kong images before: $(docker image ls -q "$PROJECT-kong" | wc -l)"
echo "\$ docker compose up --dry-run -d postgres"
dc next_set up --dry-run -d postgres
echo "[exit $?]"
echo "\$ docker compose up -d --wait postgres"
dc next_set up -d --wait postgres
echo "[exit $?]"
docker ps -a --filter "name=$PROJECT" --format '{{.Names}} {{.Status}}'
echo "kong images after: $(docker image ls -q "$PROJECT-kong" | wc -l)"

h "Q3 missing or empty OPENAI_API_KEY"
for f in no_openai empty_openai; do
  echo "\$ docker compose --env-file $f.env config"
  dc "$f" config >/dev/null
  echo "[exit $?]"
  echo "\$ docker compose --env-file $f.env down"
  dc "$f" down
  echo "[exit $?]"
  docker ps -a --filter "name=$PROJECT" --format 'still there: {{.Names}} {{.Status}}'
done

h "Q4 bare KONG_LLM_API_KEY_NEXT: key"
dc next_set build -q kong
for f in next_set next_empty next_absent; do
  echo "--- $f.env: $(grep '^KONG_LLM_API_KEY_NEXT' "$W/$f.env" || echo '(no NEXT line)')"
  echo "\$ docker compose config | grep NEXT"
  dc "$f" config | grep 'KONG_LLM_API_KEY_NEXT'
  echo "\$ docker compose run --rm --no-deps --entrypoint sh kong -c ..."
  dc "$f" run --rm --no-deps -T --entrypoint sh kong -c \
    'if [ -z "${KONG_LLM_API_KEY_NEXT+x}" ]; then echo "container: unset"; else echo "container: set, value=[$KONG_LLM_API_KEY_NEXT]"; fi' 2>&1 | grep container
done

h "Q5 kong service healthy, docker compose logs (NEXT empty)"
echo "\$ docker compose up -d --wait kong"
dc next_empty up -d --wait --wait-timeout 120 kong
echo "[exit $?]"
dc next_empty ps kong
for route in answer embeddings; do
  docker run --rm --name "$PROJECT-curl" --network "${PROJECT}_default" "$CURLIMG" -sS -o /dev/null \
    -w "$route status=%{http_code}\n" -H "apikey: $CK" -H 'Content-Type: application/json' \
    --data '{"model":"text-embedding-3-small","input":"hi"}' "http://kong:8000/llm/$route?probe=secret123"
done
sleep 2
dc next_empty logs --no-color kong >"$LOGS/compose-kong.log" 2>&1
grep -E '\[(error|crit|alert|emerg)\]' "$LOGS/compose-kong.log"
for word in secret123 "$OK" "$CK" "$NK"; do
  echo "$word: $(grep -c -- "$word" "$LOGS/compose-kong.log")"
done

h "cleanup"
done_all
docker ps -a --filter "name=$PROJECT" --format '{{.Names}}'
docker network ls --filter "name=$PROJECT" --format '{{.Name}}'
docker volume ls --filter "name=$PROJECT" --format '{{.Name}}'
docker image ls --filter "reference=$PROJECT*" --format '{{.Repository}}'
echo done
