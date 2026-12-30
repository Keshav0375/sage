#!/usr/bin/env bash
# The embeddings model check against the caller's Content-Type, before and after one header rewrite.
# Run: bash ct.sh > ct.out 2>&1
S=ct
. "$(dirname "$0")/lib.sh"
trap cleanup EXIT
setup
start_stub
bodies
start_curl

sed 's|\["Accept-Encoding"\]}, "add": {"headers": \["Accept-Encoding:gzip"\]|["Accept-Encoding", "Content-Type"]}, "add": {"headers": ["Accept-Encoding:gzip", "Content-Type:application/json"]|' \
  "$C/kong.yml.tmpl" >"$W/ct.tmpl"
chmod 644 "$W/ct.tmpl"
h "template change"
diff "$C/kong.yml.tmpl" "$W/ct.tmpl"

U="http://kong:8000/llm/embeddings"
A="apikey: $CK"
OTHER='{"model":"text-embedding-3-large","input":"hi"}'
RIGHT='{"model":"text-embedding-3-small","input":"hi"}'
cases() {
  req "$1 other model, application/json" -H "$A" -H "Content-Type: application/json" --data-binary "$OTHER" "$U"
  req "$1 other model, text/plain" -H "$A" -H "Content-Type: text/plain" --data-binary "$OTHER" "$U"
  req "$1 other model, no Content-Type" -H "$A" -H "Content-Type:" --data-binary "$OTHER" "$U"
  req "$1 right model, text/plain" -H "$A" -H "Content-Type: text/plain" --data-binary "$RIGHT" "$U"
  req "$1 right model, application/json" -H "$A" -H "Content-Type: application/json" --data-binary "$RIGHT" "$U"
  req "$1 not JSON, text/plain" -H "$A" -H "Content-Type: text/plain" --data-binary 'not json' "$U"
  req "$1 right model, exactly cap, chunked" -H "$A" -H "Content-Type: application/json" -H "Transfer-Encoding: chunked" --data-binary @/w/emb_cap.json "$U"
}
h "decided template"
start_kong before -e OPENAI_UPSTREAM_URL=http://openai-stub:8080 || exit 1
cases before:
h "with the Content-Type rewrite"
start_kong after -e OPENAI_UPSTREAM_URL=http://openai-stub:8080 -v "$W/ct.tmpl:/opt/kong/kong.yml.tmpl:ro" || exit 1
cases after:
docker exec "$STUB" python /stub/gzclient.py

counts
h "cleanup"
cleanup
docker ps -a --filter "name=$P-" --format '{{.Names}}'
docker network ls --filter "name=$P-" --format '{{.Name}}'
echo done
