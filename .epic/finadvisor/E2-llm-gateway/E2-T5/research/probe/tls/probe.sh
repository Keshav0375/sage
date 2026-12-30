#!/usr/bin/env bash
# Probe only (E2-T5 tls): what makes kong:3.9.5 verify the upstream certificate. Demo key, internal
# network, no host ports. Private keys live only in a docker volume that is removed at the end.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
STUB_SRC=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T5/backend/scripts/spikes/s_k1/stub_openai.py
PY=python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
IMG=kong:3.9.5
NET=e2t5-tls-net
VOL=e2t5-tls-certs
STUB=e2t5-tls-stub
K=e2t5-tls-kong
TMP=/private/tmp/claude-501/s/498598513722/scratchpad/e2t5-tls-cfg
CA_ID=11111111-1111-4111-8111-111111111111
SYSTEM=/etc/ssl/certs/ca-certificates.crt

cleanup() {
  docker rm -f "$K" "$STUB" >/dev/null 2>&1
  docker network rm "$NET" >/dev/null 2>&1
  docker volume rm "$VOL" >/dev/null 2>&1
  rm -f "$TMP"/*.yml "$TMP"/*.crt
}
trap cleanup EXIT
cleanup
mkdir -p "$TMP"

docker network create --internal "$NET" >/dev/null
docker volume create "$VOL" >/dev/null

echo "== certificates (openssl in $PY)"
docker run --rm --name e2t5-tls-gen -v "$VOL:/tls" -w /tls "$PY" sh -ec '
q() { openssl req -x509 -newkey rsa:2048 -nodes -days 2 "$@" 2>/dev/null; }
q -subj /CN=e2t5-test-ca -keyout ca.key -out ca.crt
q -subj /CN=e2t5-other-ca -keyout other.key -out other.crt
leaf="-addext basicConstraints=critical,CA:FALSE -addext extendedKeyUsage=serverAuth"
inter="-addext basicConstraints=critical,CA:TRUE -addext keyUsage=critical,keyCertSign"
q -CA ca.crt -CAkey ca.key -subj /CN=openai-stub $leaf -addext subjectAltName=DNS:openai-stub,DNS:api.openai.com -keyout stub.key -out stub.crt
q -CA ca.crt -CAkey ca.key -subj /CN=int1 $inter -keyout int1.key -out int1.crt
q -CA int1.crt -CAkey int1.key -subj /CN=int2 $inter -keyout int2.key -out int2.crt
q -CA int2.crt -CAkey int2.key -subj /CN=openai-stub $leaf -addext subjectAltName=DNS:openai-stub -keyout leaf2.key -out leaf2.crt
cat leaf2.crt int2.crt int1.crt >chain.crt
chmod 644 *.crt
openssl version
openssl verify -CAfile ca.crt stub.crt
cat int1.crt int2.crt >/tmp/untrusted.pem
openssl verify -CAfile ca.crt -untrusted /tmp/untrusted.pem leaf2.crt
openssl x509 -in stub.crt -noout -ext subjectAltName,basicConstraints
'
docker run --rm --name e2t5-tls-gen -v "$VOL:/tls:ro" "$PY" cat /tls/ca.crt >"$TMP/ca.crt"
docker run --rm --name e2t5-tls-gen -v "$VOL:/tls:ro" "$PY" cat /tls/other.crt >"$TMP/other.crt"

docker run -d --name "$STUB" --network "$NET" \
  --network-alias openai-stub --network-alias openai-wrong --network-alias api.openai.com \
  -v "$VOL:/tls:ro" -v "$STUB_SRC:/stub/stub_openai.py:ro" -v "$HERE:/probe:ro" \
  "$PY" python -u /probe/tls_stub.py >/dev/null

# cfg <file> <chat base url> <emb service url> <emb upstream_url option or ""> <service lines> <ca file or "">
cfg() {
  local out="$TMP/$1.yml" base="$2" emb="$3" opt="$4" tls="$5" ca="$6"
  {
    echo '_format_version: "3.0"'
    if [ -n "$ca" ]; then
      echo "ca_certificates:"
      echo "  - id: $CA_ID"
      echo "    cert: |"
      sed 's/^/      /' "$ca"
    fi
    echo "services:"
    for r in "answer false" "answer-buf true"; do
      set -- $r
      cat <<EOF
  - name: llm-$1
    url: $base/v1/chat/completions
    retries: 0
$tls
    routes:
      - name: llm-$1
        paths: ["~/llm/$1$"]
        methods: ["POST"]
        response_buffering: $2
        plugins:
          - name: request-transformer
            config:
              remove: {headers: ["Authorization", "apikey"]}
              add: {headers: ["Authorization:Bearer demo-openai-api-key"]}
EOF
    done
    cat <<EOF
  - name: llm-embeddings
    url: $emb
    retries: 0
$tls
    routes:
      - name: llm-embeddings
        paths: ["~/llm/embeddings$"]
        methods: ["POST"]
        response_buffering: false
        plugins:
          - name: ai-proxy
            config:
              route_type: preserve
              auth: {header_name: Authorization, header_value: "Bearer demo-openai-api-key"}
              model:
                provider: openai
                name: text-embedding-3-small
                options: {upstream_path: /v1/embeddings$opt}
EOF
  } >"$out"
  chmod 644 "$out"
}

# case_ <cfg name> <title> [extra docker run args]
case_() {
  local name="$1" title="$2"
  shift 2
  echo
  echo "== $name: $title"
  echo "   kong env: ${*:-(none)}"
  docker rm -f "$K" >/dev/null 2>&1
  docker run -d --name "$K" --network "$NET" --network-alias kong \
    -v "$TMP/$name.yml:/opt/kong.yml:ro" -v "$VOL:/tls:ro" \
    -e KONG_DATABASE=off -e KONG_DECLARATIVE_CONFIG=/opt/kong.yml -e KONG_ADMIN_LISTEN=off \
    -e KONG_PROXY_LISTEN=0.0.0.0:8000 -e KONG_STATUS_LISTEN=0.0.0.0:8100 \
    -e KONG_PROXY_ERROR_LOG=/dev/stderr -e KONG_PROXY_ACCESS_LOG=off "$@" "$IMG" >/dev/null
  local ready=0
  for _ in $(seq 1 60); do
    [ "$(docker inspect -f '{{.State.Running}}' "$K")" = true ] || break
    docker exec "$STUB" python -c 'import urllib.request as u; u.urlopen("http://kong:8100/status/ready", timeout=2)' >/dev/null 2>&1 && { ready=1; break; }
    sleep 0.5
  done
  if [ "$ready" != 1 ]; then
    echo "  KONG DID NOT START"
    docker logs "$K" 2>&1 | grep -E 'emerg|rror' | head -n 4
    return
  fi
  for route in answer answer-buf embeddings; do
    docker exec "$STUB" python /probe/client.py "$route"
  done
  docker logs "$K" 2>&1 | grep -oE '(upstream SSL certificate .{0,60}|unable to (set|get) upstream.{0,60}|SSL_do_handshake\(\) failed.{0,80})' |
    sed -E 's/ while SSL.*//' | sort | uniq -c
}

WIDE=(-e KONG_NGINX_PROXY_PROXY_SSL_VERIFY=on -e "KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=$SYSTEM" -e KONG_NGINX_PROXY_PROXY_SSL_VERIFY_DEPTH=5)
TESTCA=(-e KONG_NGINX_PROXY_PROXY_SSL_VERIFY=on -e KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/tls/ca.crt -e KONG_NGINX_PROXY_PROXY_SSL_VERIFY_DEPTH=5)
PH_HTTP=http://localhost:32000
PH_HTTPS=https://localhost:32000
S=https://openai-stub
W=https://openai-wrong

cfg c01 $S $PH_HTTP ", upstream_url: $S/v1/embeddings" "" ""
case_ c01 "Kong defaults, private-CA upstream (nothing verifies?)"
cfg c02 $S $PH_HTTP ", upstream_url: $S/v1/embeddings" "" ""
case_ c02 "nginx-wide verify, system bundle, private-CA upstream: expect 502/0" "${WIDE[@]}"
docker exec "$K" grep -nE 'proxy_ssl_' /usr/local/kong/nginx-kong.conf | head -n 20
cfg c03 $S $PH_HTTP ", upstream_url: $S/v1/embeddings" "" ""
case_ c03 "nginx-wide verify, test CA trusted, right name: expect 200/1" "${TESTCA[@]}"
cfg c04 $W $PH_HTTP ", upstream_url: $W/v1/embeddings" "" ""
case_ c04 "nginx-wide verify, test CA trusted, wrong host name: expect 502/0" "${TESTCA[@]}"
cfg c05 https://api.openai.com $PH_HTTP "" "" ""
case_ c05 "impostor at api.openai.com, ai-proxy default target, system bundle: expect 502/0" "${WIDE[@]}"
cfg c06 https://api.openai.com $PH_HTTP "" "" ""
case_ c06 "api.openai.com alias, ai-proxy default target, test CA: expect 200/1" "${TESTCA[@]}"
cfg c07 http://openai-stub:8080 $PH_HTTP ", upstream_url: http://openai-stub:8080/v1/embeddings" "" ""
case_ c07 "nginx-wide verify, plain http upstream: expect 200/1" "${WIDE[@]}"
cfg c08 $S $PH_HTTP ", upstream_url: $S/v1/embeddings" "" ""
case_ c08 "PROXY_SSL_VERIFY=on without a trusted certificate" -e KONG_NGINX_PROXY_PROXY_SSL_VERIFY=on
cfg c09 $S:8444 $PH_HTTP ", upstream_url: $S:8444/v1/embeddings" "" ""
case_ c09 "two intermediates, default verify depth" -e KONG_NGINX_PROXY_PROXY_SSL_VERIFY=on -e KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/tls/ca.crt
cfg c10 $S:8444 $PH_HTTP ", upstream_url: $S:8444/v1/embeddings" "" ""
case_ c10 "two intermediates, verify depth 5" "${TESTCA[@]}"

SVC="    tls_verify: true
    tls_verify_depth: 5
    ca_certificates: [$CA_ID]"
cfg c11 $S $PH_HTTPS ", upstream_url: $S/v1/embeddings" "$SVC" "$TMP/ca.crt"
case_ c11 "per-service tls_verify + test CA, right name: expect 200/1"
cfg c12 $S $PH_HTTPS ", upstream_url: $S/v1/embeddings" "$SVC" "$TMP/other.crt"
case_ c12 "per-service tls_verify + OTHER CA (untrusted upstream): expect 502/0"
cfg c13 $W $PH_HTTPS ", upstream_url: $W/v1/embeddings" "$SVC" "$TMP/ca.crt"
case_ c13 "per-service tls_verify + test CA, wrong host name: expect 502/0"
cfg c14 $S $PH_HTTPS ", upstream_url: $S/v1/embeddings" "    tls_verify: true" ""
case_ c14 "per-service tls_verify only, no CA anywhere, private-CA upstream"
cfg c15 $S $PH_HTTPS ", upstream_url: $S/v1/embeddings" "    tls_verify: false" ""
case_ c15 "nginx-wide verify + service tls_verify false, private-CA upstream" "${WIDE[@]}"

echo
echo "== c16: tls_verify on an http service url"
cfg c16 http://openai-stub:8080 $PH_HTTP ", upstream_url: http://openai-stub:8080/v1/embeddings" "    tls_verify: true" ""
docker run --rm --name e2t5-tls-gen -v "$TMP/c16.yml:/opt/kong.yml:ro" -e KONG_DATABASE=off "$IMG" kong config parse /opt/kong.yml 2>&1 | head -c 700
echo

echo
echo "== SNI seen by the stub (all cases)"
docker logs "$STUB" 2>&1 | grep '^sni' | sort | uniq -c
