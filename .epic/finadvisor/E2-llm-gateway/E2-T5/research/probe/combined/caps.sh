#!/usr/bin/env bash
# Size cap with key-auth and rate-limiting, the cut-reply check, amd64. Run: bash caps.sh > caps.out 2>&1
S=caps
. "$(dirname "$0")/lib.sh"
cleanup_all() {
  cleanup
  docker rm -f "$P-amd64k" >/dev/null 2>&1
  docker image rm "$P-amd64" >/dev/null 2>&1
}
trap cleanup_all EXIT
setup
start_stub
bodies
start_curl

h "image env"
docker image inspect "$IMG" --format '{{range .Config.Env}}{{println .}}{{end}}' | grep KONG
start_kong main -e OPENAI_UPSTREAM_URL=http://openai-stub:8080 || exit 1
h "rendered nginx directives"
docker exec "$KONG" grep -nE 'client_max_body_size|client_body_buffer_size|proxy_ssl_(verify|trusted|name|server)' /usr/local/kong/nginx-kong.conf

J="Content-Type: application/json"
E="Expect: 100-continue"
A="apikey: $CK"
T="Transfer-Encoding: chunked"
for route in answer embeddings; do
  k=chat
  [ "$route" = embeddings ] && k=emb
  U="http://kong:8000/llm/$route?probe=secret123"
  h "$route"
  req "$route: small, Content-Length" -H "$A" -H "$J" --data-binary "@/w/${k}_small.json" "$U"
  req "$route: small, next key" -H "apikey: $NK" -H "$J" --data-binary "@/w/${k}_small.json" "$U"
  req "$route: exactly cap, Content-Length" -H "$A" -H "$J" -H "$E" --data-binary "@/w/${k}_cap.json" "$U"
  req "$route: exactly cap, chunked" -H "$A" -H "$J" -H "$E" -H "$T" --data-binary "@/w/${k}_cap.json" "$U"
  req "$route: cap+1, Content-Length, curl default headers" -H "$A" -H "$J" --data-binary "@/w/${k}_over.json" "$U"
  req "$route: cap+1, Content-Length, Expect" -H "$A" -H "$J" -H "$E" --data-binary "@/w/${k}_over.json" "$U"
  req "$route: cap+1, chunked, Expect" -H "$A" -H "$J" -H "$E" -H "$T" --data-binary "@/w/${k}_over.json" "$U"
done

h "embeddings model check by Content-Type"
for ct in application/json text/plain; do
  req "model text-embedding-3-large sent as $ct" -H "$A" -H "Content-Type: $ct" \
    --data-binary '{"model":"text-embedding-3-large","input":"hi"}' "http://kong:8000/llm/embeddings?probe=secret123"
done

h "cut-reply check: decided config, copied stub with the gzip addition"
docker exec "$STUB" python /stub/gzclient.py
h "mutation: template without the Accept-Encoding:gzip line, stub with the addition"
sed '/Accept-Encoding:gzip/d' "$C/kong.yml.tmpl" >"$W/nogzip.tmpl"
chmod 644 "$W/nogzip.tmpl"
start_kong mutated -e OPENAI_UPSTREAM_URL=http://openai-stub:8080 -v "$W/nogzip.tmpl:/opt/kong/kong.yml.tmpl:ro"
docker exec "$STUB" python /stub/gzclient.py
h "same mutation, stub WITHOUT the gzip addition"
cp "$STUB_SRC" "$W/stub/stub_openai.py"
start_stub
docker exec "$STUB" python /stub/gzclient.py

counts

h "linux/amd64 image on this host"
docker buildx build -q --platform linux/amd64 --load -t "$P-amd64" "$C"
docker run -d --platform linux/amd64 --name "$P-amd64k" --network "$NET" \
  -e "OPENAI_API_KEY=$OK" -e "KONG_LLM_API_KEY=$CK" "$P-amd64" >/dev/null
sleep 45
docker inspect -f 'running={{.State.Running}} health={{.State.Health.Status}}' "$P-amd64k"
docker exec "$P-amd64k" sh -c 'uname -m; ls -lL /etc/ssl/certs/ca-certificates.crt; grep -E "proxy_ssl_(verify|trusted)" /usr/local/kong/nginx-kong.conf; kong health'
docker logs "$P-amd64k" 2>&1 | grep -E '\[(error|crit|alert|emerg)\]'

h "cleanup"
cleanup_all
docker ps -a --filter "name=$P-" --format '{{.Names}}'
docker network ls --filter "name=$P-" --format '{{.Name}}'
echo done
