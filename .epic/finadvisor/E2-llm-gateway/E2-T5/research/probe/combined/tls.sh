#!/usr/bin/env bash
# Upstream TLS on the combined image. Run: bash tls.sh > tls.out 2>&1
S=tls
. "$(dirname "$0")/lib.sh"
trap cleanup EXIT
setup
docker volume create "$VOL" >/dev/null

h "certificates (private keys stay in the volume, removed at the end)"
docker run --rm --name "$P-gen" --network none -v "$VOL:/tls" -w /tls "$PY" sh -ec '
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=fa-test-ca -keyout ca.key -out ca.crt 2>/dev/null
openssl req -x509 -CA ca.crt -CAkey ca.key -newkey rsa:2048 -nodes -days 2 -subj /CN=openai-stub \
  -addext basicConstraints=critical,CA:FALSE -addext extendedKeyUsage=serverAuth \
  -addext subjectAltName=DNS:openai-stub -keyout stub.key -out stub.crt 2>/dev/null
chmod 644 ca.crt stub.crt; rm ca.key; ls -l; openssl verify -CAfile ca.crt stub.crt'

start_stub -v "$VOL:/tls:ro" -e STUB_TLS_CERT=/tls/stub.crt -e STUB_TLS_KEY=/tls/stub.key
bodies
start_curl

CA="KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/tls/ca.crt"
both() { # case name
  for route in answer embeddings; do
    k=chat
    [ "$route" = embeddings ] && k=emb
    req "$1 /llm/$route" -H "apikey: $CK" -H "Content-Type: application/json" \
      --data-binary "@/w/${k}_small.json" "http://kong:8000/llm/$route?probe=secret123"
  done
}

h "untrusted CA: image ENV only"
start_kong untrusted -v "$VOL:/tls:ro" -e OPENAI_UPSTREAM_URL=https://openai-stub:8443 && both untrusted
h "trusted CA: -e overrides the Dockerfile ENV"
start_kong trusted -v "$VOL:/tls:ro" -e OPENAI_UPSTREAM_URL=https://openai-stub:8443 -e "$CA" && {
  docker exec "$KONG" grep -n 'proxy_ssl_trusted_certificate' /usr/local/kong/nginx-kong.conf
  both trusted
}
h "wrong name, same CA trusted"
start_kong wrongname -v "$VOL:/tls:ro" -e OPENAI_UPSTREAM_URL=https://openai-wrong:8443 -e "$CA" && both wrongname

counts
h "cleanup"
cleanup
docker ps -a --filter "name=$P-" --format '{{.Names}}'
docker network ls --filter "name=$P-" --format '{{.Name}}'
docker volume ls --filter "name=$P-" --format '{{.Name}}'
echo done
