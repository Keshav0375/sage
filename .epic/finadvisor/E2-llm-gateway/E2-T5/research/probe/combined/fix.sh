#!/usr/bin/env bash
# The final image (combined + the log setting + reports off) on every path again. Run: bash fix.sh > fix.out 2>&1
S=fix
. "$(dirname "$0")/lib.sh"
trap cleanup EXIT
setup
sed 's|^USER kong$|ENV KONG_ANONYMOUS_REPORTS=off KONG_NGINX_LOCATION_ERROR_LOG="logs/error.log crit"\
USER kong|' "$C/Dockerfile" >"$W/Dockerfile"
h "lines added to the combined Dockerfile"
diff "$C/Dockerfile" "$W/Dockerfile"
docker build -q -t "$IMG" -f "$W/Dockerfile" "$C" || exit 1

docker volume create "$VOL" >/dev/null
docker run --rm --name "$P-gen" --network none -v "$VOL:/tls" -w /tls "$PY" sh -ec '
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=fa-test-ca -keyout ca.key -out ca.crt 2>/dev/null
openssl req -x509 -CA ca.crt -CAkey ca.key -newkey rsa:2048 -nodes -days 2 -subj /CN=openai-stub \
  -addext basicConstraints=critical,CA:FALSE -addext extendedKeyUsage=serverAuth \
  -addext subjectAltName=DNS:openai-stub -keyout stub.key -out stub.crt 2>/dev/null
chmod 644 ca.crt stub.crt; rm ca.key'
start_stub -v "$VOL:/tls:ro" -e STUB_TLS_CERT=/tls/stub.crt -e STUB_TLS_KEY=/tls/stub.key
bodies
start_curl

J="Content-Type: application/json"
E="Expect: 100-continue"
A="apikey: $CK"
T="Transfer-Encoding: chunked"
start_kong main -e OPENAI_UPSTREAM_URL=http://openai-stub:8080 || exit 1
h "rendered error_log lines and server blocks"
docker exec "$KONG" grep -nE '^ *(error_log|location (/|@unbuffered_response) )' /usr/local/kong/nginx-kong.conf
h "cut-reply check"
docker exec "$STUB" python /stub/gzclient.py
for route in answer embeddings; do
  k=chat
  [ "$route" = embeddings ] && k=emb
  U="http://kong:8000/llm/$route?probe=secret123"
  SMALL="@/w/${k}_small.json"
  h "$route"
  req "$route: 200 normal" -H "$A" -H "$J" --data-binary "$SMALL" "$U"
  req "$route: 401" -H "$J" --data-binary "$SMALL" "$U"
  req "$route: 413 Content-Length" -H "$A" -H "$J" -H "$E" --data-binary "@/w/${k}_over.json" "$U"
  req "$route: 413 chunked" -H "$A" -H "$J" -H "$E" -H "$T" --data-binary "@/w/${k}_over.json" "$U"
  req "$route: exactly cap, Content-Length" -H "$A" -H "$J" -H "$E" --data-binary "@/w/${k}_cap.json" "$U"
  req "$route: upstream closes with no reply" -H "$A" -H "$J" -H "X-Stub-Mode: close" --data-binary "$SMALL" "$U"
  req "$route: upstream closes mid-body" -H "$A" -H "$J" -H "X-Stub-Mode: cut" --data-binary "$SMALL" "$U"
  req "$route: upstream read timeout (65 s)" -H "$A" -H "$J" -H "X-Stub-Mode: slow" --data-binary "$SMALL" "$U"
done
h "404"
req "unknown path" -H "$A" "http://kong:8000/v1/me?probe=secret123"

others() { # label, kong env args
  local name="$1"
  shift
  start_kong "$name" "$@" || return
  for route in answer embeddings; do
    k=chat
    [ "$route" = embeddings ] && k=emb
    req "$name $route" -H "apikey: $CK" -H "Content-Type: application/json" \
      --data-binary "@/w/${k}_small.json" "http://kong:8000/llm/$route?probe=secret123"
  done
}
CA="KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/tls/ca.crt"
h "TLS on the final image"
others tls-untrusted -v "$VOL:/tls:ro" -e OPENAI_UPSTREAM_URL=https://openai-stub:8443
others tls-trusted -v "$VOL:/tls:ro" -e OPENAI_UPSTREAM_URL=https://openai-stub:8443 -e "$CA"
others tls-wrongname -v "$VOL:/tls:ro" -e OPENAI_UPSTREAM_URL=https://openai-wrong:8443 -e "$CA"
h "errors that happen before Kong hands the request on"
others refused -e OPENAI_UPSTREAM_URL=http://openai-stub:9
others dns -e OPENAI_UPSTREAM_URL=http://e2t5-nohost:8080

counts

h "comparison: KONG_LOG_LEVEL=crit instead (location setting cancelled)"
LOGS="$W"
start_kong crit -e "KONG_NGINX_LOCATION_ERROR_LOG=logs/error.log notice" -e KONG_LOG_LEVEL=crit \
  -v "$VOL:/tls:ro" -e OPENAI_UPSTREAM_URL=https://openai-stub:8443 && {
  req "crit: 413 Content-Length" -H "$A" -H "$J" -H "$E" --data-binary "@/w/chat_over.json" "http://kong:8000/llm/answer?probe=secret123"
  req "crit: TLS verify failure" -H "$A" -H "$J" --data-binary "@/w/chat_small.json" "http://kong:8000/llm/answer?probe=secret123"
}

h "cleanup"
cleanup
docker ps -a --filter "name=$P-" --format '{{.Names}}'
docker network ls --filter "name=$P-" --format '{{.Name}}'
docker volume ls --filter "name=$P-" --format '{{.Name}}'
echo done
