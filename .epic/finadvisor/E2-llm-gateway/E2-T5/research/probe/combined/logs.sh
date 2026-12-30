#!/usr/bin/env bash
# What docker logs shows for each path, with ?probe=secret123. Run: bash logs.sh > logs.out 2>&1
S=logs
. "$(dirname "$0")/lib.sh"
trap cleanup EXIT
setup
start_stub
bodies
start_curl
start_kong main -e OPENAI_UPSTREAM_URL=http://openai-stub:8080 || exit 1

h "start-up lines at warn and above"
docker logs "$KONG" 2>&1 | grep -E '\[(warn|error|crit|alert|emerg)\]'

J="Content-Type: application/json"
E="Expect: 100-continue"
A="apikey: $CK"
T="Transfer-Encoding: chunked"
for route in answer embeddings; do
  k=chat
  [ "$route" = embeddings ] && k=emb
  U="http://kong:8000/llm/$route?probe=secret123"
  S_BODY="@/w/${k}_small.json"
  h "$route"
  req "$route: 200 normal" -H "$A" -H "$J" --data-binary "$S_BODY" "$U"
  req "$route: 401 no apikey" -H "$J" --data-binary "$S_BODY" "$U"
  req "$route: 401 wrong apikey" -H "apikey: wrong" -H "$J" --data-binary "$S_BODY" "$U"
  req "$route: 413 Content-Length" -H "$A" -H "$J" -H "$E" --data-binary "@/w/${k}_over.json" "$U"
  req "$route: 413 chunked" -H "$A" -H "$J" -H "$E" -H "$T" --data-binary "@/w/${k}_over.json" "$U"
  req "$route: exactly cap chunked (body spills to disk)" -H "$A" -H "$J" -H "$E" -H "$T" --data-binary "@/w/${k}_cap.json" "$U"
  req "$route: upstream closes with no reply" -H "$A" -H "$J" -H "X-Stub-Mode: close" --data-binary "$S_BODY" "$U"
  req "$route: upstream closes mid-body" -H "$A" -H "$J" -H "X-Stub-Mode: cut" --data-binary "$S_BODY" "$U"
  req "$route: upstream read timeout (65 s)" -H "$A" -H "$J" -H "X-Stub-Mode: slow" --data-binary "$S_BODY" "$U"
  req "$route: client gives up after 2 s" -H "$A" -H "$J" -H "X-Stub-Mode: slow" --data-binary "$S_BODY" --max-time 2 "$U"
done

h "404"
req "unknown path" -H "$A" -H "$J" --data-binary '{}' "http://kong:8000/llm/nope?probe=secret123"
req "another path" -H "$A" "http://kong:8000/v1/me?probe=secret123"
req "GET on a POST route" -H "$A" "http://kong:8000/llm/answer?probe=secret123"

h "upstream connection refused"
start_kong refused -e OPENAI_UPSTREAM_URL=http://openai-stub:9 && for route in answer embeddings; do
  k=chat
  [ "$route" = embeddings ] && k=emb
  req "$route: connection refused" -H "$A" -H "$J" --data-binary "@/w/${k}_small.json" "http://kong:8000/llm/$route?probe=secret123"
done

h "upstream host does not resolve"
start_kong dns -e OPENAI_UPSTREAM_URL=http://e2t5-nohost:8080 && for route in answer embeddings; do
  k=chat
  [ "$route" = embeddings ] && k=emb
  req "$route: name does not resolve" -H "$A" -H "$J" --data-binary "@/w/${k}_small.json" "http://kong:8000/llm/$route?probe=secret123"
done

counts
h "cleanup"
cleanup
docker ps -a --filter "name=$P-" --format '{{.Names}}'
docker network ls --filter "name=$P-" --format '{{.Name}}'
echo done
