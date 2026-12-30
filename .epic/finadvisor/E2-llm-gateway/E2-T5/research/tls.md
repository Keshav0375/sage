# E2-T5 How does Kong OSS 3.9.5 verify the upstream certificate on all five /llm routes, and how is it proven?

## Answer
Use the **nginx-wide** setting, as three `ENV` lines in `kong/Dockerfile`:

```
KONG_NGINX_PROXY_PROXY_SSL_VERIFY=on
KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/etc/ssl/certs/ca-certificates.crt
KONG_NGINX_PROXY_PROXY_SSL_VERIFY_DEPTH=5
```

Set no `tls_verify`, `ca_certificates` or `preserve_host` in `kong.yml.tmpl`. It covers plain services and `ai-proxy` preserve, checks chain and host name, and leaves a plain-http upstream working. All of this is measured on stock `kong:3.9.5` (arm64). Without it Kong accepts a private-CA upstream and sends the request (200): the silent failure is real.

## Options
| | A. nginx-wide env (chosen) | B. service `tls_verify` + `ca_certificates` |
|---|---|---|
| plain chat routes | covered (c02-c04) | covered (c11-c13) |
| embeddings, ai-proxy preserve | covered (c02-c06) | covered, only if the placeholder `url` becomes `https://` |
| host name + SNI | `$upstream_host` (c04) | same (c13) |
| http upstream | ignored, 200 (c07) | config parse fails (c16), so the template needs a branch |
| trust source | system bundle file | PEM entities in `kong.yml`; no "system" value, real roots would have to be copied in |
| a new route | covered | covered only if its service repeats the lines |
| setup error | Kong does not start without a trust file (c08) | a failed verify/CA-store call is only logged |

Service value against nginx-wide: unset (nil) inherits it (c02: no service sets it, 502); `false` **overrides** it and turns verification off (c15: 200); `true` turns it on alone, but with no CA anywhere every upstream is refused (c14).

## Evidence
Kong source copied from the image `kong:3.9.5` (`/usr/local/share/lua/5.1/kong/`):
- `db/schema/entities/services.lua:45`: "If not set, the global level config `proxy_ssl_verify` will be used." `:61-72`: `tls_verify`, `tls_verify_depth`, `ca_certificates` must be null unless protocol is https or tls.
- `runloop/upstream_ssl.lua:44-51`: `if tls_verify ~= nil then ... set_upstream_ssl_verify(tls_verify)` (so `false` overrides); a failure only logs. `:65-76`: a CA store failure only logs.
- `runloop/handler.lua:845`: `set_service_ssl(ctx)` uses the route's Service before plugins run. `:1379-1381`: `response_buffering: false` does `exec("@unbuffered_response")`; the service setting survived it (answer and answer-buf agree in c11-c13).
- `templates/nginx_kong.lua:135-137` injects `nginx_proxy_*` into the proxy server block; `:207-208`, `:242-243`, `:312-313`: `proxy_ssl_name $upstream_host; proxy_ssl_server_name on;`.
- `runloop/balancer/init.lua:440-466`: `$upstream_host` is the target host name (`:port` added when not default). `preserve_host` returns early (`:441`), so the client's Host would be checked instead (`handler.lua:1406-1409`; source-read).
- `llm/drivers/openai.lua:201-219`: preserve takes scheme, host, port from `upstream_url`, else `https://api.openai.com:443` + `upstream_path` (`llm/drivers/shared.lua:93`), then `set_scheme`, `set_target`. It sets no TLS option. `shared.lua:55,93`: env `OPENAI_TEST_PORT` makes that default **http**.
- `init.lua:1383-1393`: the keepalive pool key has no verify flag; mixed per-service settings to one host could share a connection (source-read, not measured).

nginx:
- https://nginx.org/en/docs/http/ngx_http_proxy_module.html (read 2026-12-30): `proxy_ssl_verify` default `off`, `proxy_ssl_verify_depth` default `1`, `proxy_ssl_name` is the name verified and sent in SNI.
- https://raw.githubusercontent.com/nginx/nginx/release-1.25.3/src/http/ngx_http_upstream.c (fetch summary): with verify on it checks `SSL_get_verify_result`, then `ngx_ssl_check_host`; `ngx_http_upstream_ssl_name` strips the port.

Image (`research/probe/tls/image-facts.out`): `user=kong` (uid 1001); `/etc/ssl/certs/ca-certificates.crt` `-rw-r--r-- root root 168207`, 113 certificates; OpenResty 1.25.3.2, OpenSSL 3.2.3. c02 started as `kong` with that file.

Measured (`research/probe/tls/probe.out`; script `probe.sh`; internal network, demo key, stub with a private CA). Each line gives `/llm/answer` (buffering off), `answer-buf` (on) and `embeddings`, which all agreed:

```
c01 Kong defaults, private-CA upstream                    200 200 200  stub=1   <- accepts it
c02 A, system bundle, private-CA upstream                 502 502 502  stub=0   verify error (21:unable to verify the first certificate)
c03 A, trust=test CA, right name                          200 200 200  stub=1
c04 A, trust=test CA, wrong name                          502 502 502  stub=0   certificate does not match "openai-wrong"
c05 A, stub as api.openai.com, ai-proxy default target    502 502 502  stub=0   verify error (21)
c06 as c05, trust=test CA                                 200 200 200  stub=1   (SNI api.openai.com)
c07 A, plain http upstream                                200 200 200  stub=1
c08 only PROXY_SSL_VERIFY=on    KONG DID NOT START: [emerg] no proxy_ssl_trusted_certificate for proxy_ssl_verify
c09 two intermediates, default depth                      502 502 502  stub=0   verify error (20)
c10 two intermediates, depth 5                            200 200 200  stub=1
c11 B, right CA and name                                  200 200 200  stub=1
c12 B, other CA                                           502 502 502  stub=0   verify error (20)
c13 B, wrong name                                         502 502 502  stub=0   does not match "openai-wrong"
c14 B, tls_verify only, no CA                             502 502 502  stub=0   verify error (20)
c15 A + service tls_verify: false, private-CA upstream    200 200 200  stub=1
c16 B on http url    "in 'tls_verify': value must be null" (all three services)
rendered nginx-kong.conf: 94 proxy_ssl_trusted_certificate /etc/ssl/certs/ca-certificates.crt; 95 proxy_ssl_verify on; 96 proxy_ssl_verify_depth 5;
```

## For the plan
**Where.** `kong/Dockerfile` `ENV`: every deployment of the image (compose, CI, ECS) has it, whatever the entrypoint or task command. Compose, `.env.example` and the entrypoint do not mention these keys. An operator can still override an image `ENV` on purpose; the untrusted case below catches it for compose. With an http `OPENAI_UPSTREAM_URL` the settings do nothing (c07).

**Stub** (`tests/kong/stub_openai.py`): keep http :8080 (other cases and `/__requests`). When `STUB_TLS_CERT` is set, also serve TLS on 8443 from a second `ThreadingHTTPServer` sharing `StubHandler` and `RECORDS`: `ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)`, `load_cert_chain(cert, key)`, `wrap_socket(server.socket, server_side=True)`, daemon thread. `probe/tls/tls_stub.py` is the measured form (on 443 and 8444).

**`check_kong.sh http`, TLS block** (plain `docker run` of the built image, so the image's own TLS env is what runs):
1. `docker volume create` and a network. In a one-shot stub image (`python:3.12-slim`, pinned digest, has openssl), volume at `/tls`; nothing goes to git:
   ```
   openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=fa-test-ca -keyout ca.key -out ca.crt
   openssl req -x509 -CA ca.crt -CAkey ca.key -newkey rsa:2048 -nodes -days 2 -subj /CN=openai-stub \
     -addext basicConstraints=critical,CA:FALSE -addext extendedKeyUsage=serverAuth \
     -addext subjectAltName=DNS:openai-stub -keyout stub.key -out stub.crt
   chmod 644 ca.crt stub.crt; rm ca.key
   ```
2. Start the stub with aliases `openai-stub` and `openai-wrong`, `STUB_TLS_CERT=/tls/stub.crt`, `STUB_TLS_KEY=/tls/stub.key`.
3. Run Kong afresh per case (no pooled connection) with the demo keys, the volume `:ro` and `KONG_PROXY_ERROR_LOG=/dev/stderr`. `DELETE /__requests`, then from the stub container POST `/llm/answer` and `/llm/embeddings` with the `apikey` header, then count:

| case | `OPENAI_UPSTREAM_URL` | extra Kong env | status | stub count | Kong log contains |
|---|---|---|---|---|---|
| untrusted | `https://openai-stub:8443` | none | 502, 502 | 0 | `upstream SSL certificate verify error` |
| trusted | `https://openai-stub:8443` | `KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/tls/ca.crt` | 200, 200 | 2 | no certificate error |
| wrong name | `https://openai-wrong:8443` | same as trusted | 502, 502 | 0 | `upstream SSL certificate does not match` |

4. `trap` removes containers, network and volume.

The log check matters: a 502 alone can also be a dead stub. The untrusted case fails if the Dockerfile lines go missing (c01 gives 200).

**`test_render.py`:** the Dockerfile has the three lines; the rendered file has no `tls_verify` and no `preserve_host`; `docker-compose.yml` has no `PROXY_SSL` key.

**Traps.** `tls_verify: false` on any service switches verification off for it. Depth must be set (default 1 refuses a two-intermediate chain). Never set `OPENAI_TEST_PORT` on `kong`. In `preserve`, an http `upstream_url` without a port goes to 443 (`openai.lua:219`), so give the stub URL a port. An http `OPENAI_UPSTREAM_URL` sends the key in clear text and nothing here stops it: it must stay unset outside tests.

## Decisions
1. Option A, in `kong/Dockerfile`: one place covers all five routes and later ones, and needs no template branch.
2. Depth 5: Kong's own stream template uses it (`templates/nginx.lua:97`), and c09/c10 show the default is too shallow for longer chains.
3. The proof uses `docker run`, not a compose overlay, so the untrusted case carries no TLS setting from the test.
4. Optional fourth case, not required: leave `OPENAI_UPSTREAM_URL` unset, give the stub alias `api.openai.com` on an `--internal` network and add that SAN: 502, 0 (c05). It tests the exact production rendering.

## Unverified
To prove in build:
- The real `kong/` image with its entrypoint, rendered template, `key-auth` and `rate-limiting` (the probe used stock `kong:3.9.5`, hand-written config, env by `-e`, no auth plugins).
- `-e` overriding the Dockerfile `ENV` for the trusted file (the trusted case proves it).
- The stub's own TLS listener on 8443 (the probe used a wrapper on 443 and 8444).
- amd64 image (CI runners): the bundle path was checked on arm64 only. A missing file stops Kong at start.

Not measured here:
- api.openai.com's real chain against this bundle and depth 5 (no external call; first live run, E9).
- Certificate revocation is not checked by these settings (no CRL configured).
