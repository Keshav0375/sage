# E2-T2 What must E2-T2 write in backend/scripts/spikes/s_k1/ (kong-live.yml, up.sh, stub_openai.py) without breaking run.sh?

Paths are under `context/.runtime/sde/worktrees/E2-T2/backend/scripts/spikes/s_k1/` unless noted.
`K/` = `/private/tmp/claude-501/s/498598513722/scratchpad/kong395/kong/` (Lua copied from kong:3.9.5 by E2-T1).
Nothing was run for this note.

## Answer

- Leave `run.sh`, `kong.yml`, `kong-fallback.yml`, `plugins/` untouched. Add `kong-live.yml` and `up.sh`; change only `stub_openai.py`.
- `up.sh` reuses run.sh's pattern: stub container with `--network-alias openai-stub`, Kong with `-e S_K1_AUTH_HEADER` (name only) and a `sh -c` command that `sed`s the config into `/tmp/kong.yml` and execs `/docker-entrypoint.sh kong docker-start`.
- One `kong-live.yml` serves both modes with two placeholders: `__S_K1_AUTH_HEADER__` and `__S_K1_UPSTREAM__`. No `tls_*` fields in the file (schema rejects them on an `http` service); live turns verification on with three `KONG_NGINX_PROXY_PROXY_SSL_*` env values.
- The stub may change all reply content. It must keep: usage constants, rate-limit headers, one usage chunk with `choices: []`, `/__requests` record fields, first-three-gaps timing, `X-Stub-Split`, and stay one stdlib file.

## Evidence

### 1. How run.sh starts things

| what | where | quote / fact |
|---|---|---|
| key value, exported | run.sh:39-40 | `export S_K1_AUTH_HEADER="Bearer demo-$RANDOM_PART"` |
| stub | run.sh:54-57 | `--network-alias openai-stub --network-alias api.openai.com ... -v "$HERE/stub_openai.py:/stub_openai.py:ro" "$PY_IMAGE" python -u /stub_openai.py` |
| stub readiness | run.sh:59-66 | polls `GET /__requests` from the host |
| Kong | run.sh:73-79 | `-v "$config:/opt/kong.yml:ro" ... -e S_K1_AUTH_HEADER "$@" "$IMAGE" ${CONTAINER_CMD:+sh -c "$CONTAINER_CMD"}` |
| Kong readiness | run.sh:80-88 | loop: container running, then `GET /status/ready` on published 8100 (`KONG_STATUS_LISTEN=0.0.0.0:8100`, run.sh:78) |
| render | run.sh:804-805 | `sed "s\|__S_K1_AUTH_HEADER__\|$S_K1_AUTH_HEADER\|" /opt/kong.yml >/tmp/kong.yml && KONG_DECLARATIVE_CONFIG=/tmp/kong.yml exec /docker-entrypoint.sh kong docker-start` |
| cleanup, bash 3.2 | run.sh:18-31 | exit status from a flag, `bash 3.2 reports 0 to the trap when the script dies on an unbound variable` |
| body buffer | run.sh:806 | `-e KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m` |

### 2. Checks that read stub output

`cited` = schema-valid cited_answer stream. run.sh's `answer_body()` (run.sh:284-287) and `plain_body()` (293-297) both send `response_format` `cited_answer`, so both hit the new branch, streamed and not.
No file in `backend/tests/` or `tests/` imports or reads `stub_openai.py` (grep `stub_openai|s_k1|s-k1` over the worktree: only `test_spike_result_files.py`, which reads `docs/spikes/S-K1.md`).

| check (run.sh line) | needs | cited stream | rerank scores | 1024 vector |
|---|---|---|---|---|
| start, stub() (60-66, 189-197) | `GET`/`DELETE /__requests` 200, JSON list | no | no | no |
| records (226-229) | last record has `method`, `path`, `headers` (lower-case), `body_b64`, `sent` | no, if `sent` still gets every payload | no | no |
| row 1, default detail (310-316, 658) | status 200, a record, >= 4 `data:` lines, first-to-last >= 1.2 s (122-124) | no, if >= 4 events and the 3 x 0.5 s sleeps stay | - | - |
| rows 2, 3, 5, 10, 12 (328-358, 361-395, 534-573) | 200; only what the stub received | no | - | no |
| row 4 (371-388) | caller payloads == `rec["sent"]`; exactly one event with a `usage` dict and it has `choices == []`; last is `[DONE]` | no. Breaks if content chunks carry a `usage` object or a second usage chunk appears (`"usage": null` is fine) | - | - |
| row 6 (398-410) | 200 for an odd-spaced embeddings body; path, raw bytes, auth | - | - | no |
| row 7 (428-437, 460-481) | 200; non-stream chat with only `model`+`messages` of up to 1 MB; 1.5 MB embeddings body | no | no crash on a chat with no `response_format` | no |
| row 8 + Lua (137-139, 489-512; handler.lua:9-19) | exactly 1 log line per stream `prompt_tokens=7351 completion_tokens=2467 cache_write_tokens=5813`; plugin reads `data:` lines split on `\n` | no, if constants and the single usage chunk stay | - | - |
| row 9 (127-134, 515-531) | the six `x-ratelimit-*` values, streamed and not | no, if headers stay on both paths | - | - |
| row 11 (549-562) | streamed `cache_write_tokens` 5813, non-streamed 6199 | no, if constants stay | non-stream usage must stay 6199 | - |
| rows 13, 14, routes_loaded (576-631) | 200 for `{"probe": 1}` on both routes, chat with no `model`, `{"input": "hi"}` with no `model`/`dimensions` | - | stub must not require any field | ignore `dimensions`, always 1024 |
| fallback details (703-748) | as rows 4, 9, 11; also a user message that is 1.5 MB of `a` (708) with `cited_answer` | no, if the stub does not parse the user message on the cited path, or tolerates garbage | no crash on non-JSON content | - |

So none of the three changes breaks a check if the constraints hold.

- `STUB_*`: `STUB_PORT`, `STUB_CHUNK_GAP_S` (stub_openai.py:17-18). `CONTENT_EVENTS = 4` (19) drives both chunk count and the sleeps (166). With more content chunks keep "sleep before events 1..3 only" or total time grows per chunk.
- Split: `X-Stub-Split: 1` cuts any chunk containing `"usage"` (169). Keep.
- run.sh:57 mounts only `stub_openai.py`. It cannot import a sibling module or read `s_l1_passages.json`.

### 3. kong-live.yml

```yaml
_format_version: "3.0"
services:
  - name: llm-answer
    url: __S_K1_UPSTREAM__/v1/chat/completions
    retries: 0
    read_timeout: 65000
    write_timeout: 65000
    routes:
      - name: llm-answer
        paths: ["~/llm/answer$"]
        methods: ["POST"]
        response_buffering: false
        plugins:
          - name: request-transformer
            config:
              remove:
                headers: ["Authorization", "apikey", "Accept-Encoding"]
              add:
                headers: ["Authorization:__S_K1_AUTH_HEADER__", "Accept-Encoding:identity"]
  # llm-degrade (~/llm/degrade$) and llm-aux (~/llm/aux$): the same block, own names.
  # Write all three out; YAML anchors are not needed.
  - name: llm-embeddings
    url: http://localhost:32000   # nothing listens here; ai-proxy sets the target
    retries: 0
    read_timeout: 65000
    write_timeout: 65000
    routes:
      - name: llm-embeddings
        paths: ["~/llm/embeddings$"]
        methods: ["POST"]
        response_buffering: false
        plugins:
          - name: ai-proxy
            config:
              route_type: preserve
              max_request_body_size: 1048576
              auth:
                header_name: Authorization
                header_value: "{vault://env/s-k1-auth-header}"
              model:
                provider: openai
                name: text-embedding-3-small
                options:
                  upstream_path: /v1/embeddings
                  upstream_url: __S_K1_UPSTREAM__/v1/embeddings
```

`strip_path` stays default (true). No `s-k1-hello`, so no plugin mount or `KONG_PLUGINS`. Keep the placeholders out of comments (sed would write the key there too).

| point | status | source |
|---|---|---|
| D4 chat route: 200, unbuffered at every size, bytes unchanged, caller's `Authorization` replaced | measured (path `/llm/d4`, stub) | docs/spikes/S-K1.md:36-46; kong-fallback.yml:6-22 |
| `preserve` + vault reference on embeddings | measured (stub) | S-K1.md:20, :27; kong.yml:28-51 |
| `~` = regex, `$` = exact end; Kong adds `^` itself | source-read + docs; not run | K/router/utils.lua:265-266; K/router/transform.lua:317-327 (`"^" .. p:sub(2)`); router_flavor `traditional_compatible` (K/templates/kong_defaults.lua:189); https://developer.konghq.com/gateway/routing/traditional/ `paths: ["~/foo/bar$"]` (current docs, not version-pinned, read 2026-12-30) |
| exact regex path + service path gives upstream `/v1/chat/completions` with no trailing slash | UNVERIFIED (proved by `up.sh stub`: the stub 404s any other path) | |
| sub-path `/llm/answer/x` gives 404 | UNVERIFIED (add a curl to the smoke run); prefix path forwards sub-paths | follow-ups/E2-T1-chat-routes.md:31 |
| `Accept-Encoding:identity` via request-transformer (remove then add) | source-read, not run. Optional for T2, kept so a gzip SSE cannot distort time-to-first-delta | K/plugins/request-transformer/access.lua:169-232; follow-up :27-28 |
| `apikey` removed so a set `KONG_LLM_API_KEY` is not sent to OpenAI | source-read | same file :169-176 |
| live `upstream_url` https without port goes to 443; its path wins over `upstream_path` | source-read | E2-T1/research/preserve-body-vault-plugin.md:17-40 (K/llm/drivers/openai.lua:201-219) |

**One file, two modes.** `__S_K1_UPSTREAM__` = `http://openai-stub:8080` (stub) or `https://api.openai.com` (live). Both the three chat service `url`s and the embeddings `upstream_url` use it. It is not secret; render with the same `sed`.

**TLS on live.**
- Default is no verification: `tls_verify` unset uses the global `proxy_ssl_verify` (K/db/schema/entities/services.lua:45; K/runloop/upstream_ssl.lua:44-51), Kong's proxy template sets no `proxy_ssl_verify` (grep of K/templates/nginx_kong.lua: only `proxy_ssl_conf_command`, `_name`, `_server_name`, `_certificate`), nginx default is off. Docs: "Verification is disabled by default" (developer.konghq.com/operator/dataplanes/reference/service-annotations/). Source-read, not measured.
- `tls_verify`, `tls_verify_depth`, `ca_certificates` must be absent on a non-https service (services.lua:61-72), so they cannot sit in the shared file.
- Live only, on the Kong `docker run`:
  `KONG_NGINX_PROXY_PROXY_SSL_VERIFY=on`, `KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/etc/ssl/certs/ca-certificates.crt`, `KONG_NGINX_PROXY_PROXY_SSL_VERIFY_DEPTH=5`.
  The trusted-certificate key is documented (developer.konghq.com/gateway/ssl-certificates/, default none); without a store "TLS verification will always fail with 'unable to get local issuer certificate'" (kong.service PDK docs). Depth 5 copies K/templates/nginx.lua:97. The three together, and the CA path inside the image, are UNVERIFIED.
- SNI: on, name = upstream host (K/templates/nginx_kong.lua:207-208 etc.). Host header: the service or `upstream_url` host (`preserve_host` false; K/runloop/handler.lua:1143). Source-read.
- DNS: `dns_resolver = NONE` (kong_defaults.lua:164), so the container resolver is used. Live mode must not start a stub, above all not with the alias `api.openai.com`. UNVERIFIED.

**Same key in both forms.** `up.sh`: `export S_K1_AUTH_HEADER="Bearer $OPENAI_API_KEY"`, then `docker run -e S_K1_AUTH_HEADER` (no `=value`, so not in argv). Vault `{vault://env/s-k1-auth-header}` reads env `S_K1_AUTH_HEADER` (K/vaults/env/init.lua:47-53; measured, S-K1 row 13); the container `sed` puts the same value into the chat routes. Unset env fails open with an empty header (E2-T1 research (d)), so check the key before start.
The key is then readable through `docker inspect` (env), `/tmp/kong.yml` in the container, and briefly the container's `sed` argv. Local only; state it in the script header.

### 4. up.sh

| item | value |
|---|---|
| names | `fa-s-k1-live-net`, `fa-s-k1-live-stub`, `fa-s-k1-live-kong` (fixed, so `down` works in any shell; cannot equal run.sh's `fa-s-k1-$$-*`) |
| label | `fa.spike=s-k1-live` (run.sh uses `fa.spike=s-k1`; do not reuse it) |
| `down` | `docker rm -f` kong, stub; `docker network rm`; each `|| true`; needs no key; `docker info >/dev/null` first so a dead daemon is not reported as success |
| argument | `case "${1:-}" in stub\|live\|down) ;; *) usage, exit 2` |
| blank key | `live` only, before any docker call: `key="${OPENAI_API_KEY:-}"; [ -n "${key//[[:space:]]/}" ] \|\| exit 2`. Never echo it; no `set -x` |
| already up | run the `down` steps first, then start (also handles stub <-> live) |
| failed start | `STARTED=0` flag, `trap` on EXIT removes all unless `STARTED=1`; `trap 'exit 2' HUP INT TERM` (run.sh:18-31) |
| images | same as run.sh:11-12 (`S_K1_KONG_IMAGE`, pinned `PY_IMAGE`) |
| network | create it; stub (stub mode only) with `--network-alias openai-stub`, mount `stub_openai.py`, no published port |
| Kong port | `-p 127.0.0.1:8100:8000`. Host 8100 is the PROXY (container 8000). Container 8100 is the status API and is not published |
| Kong env | `KONG_DATABASE=off`, `KONG_STATUS_LISTEN=127.0.0.1:8100`, `KONG_PROXY_ERROR_LOG=/dev/stderr`, `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m`, `-e S_K1_AUTH_HEADER`, `-e S_K1_UPSTREAM`; live adds the three TLS values |
| command | `sh -c 'umask 077; sed -e "s\|__S_K1_AUTH_HEADER__\|$S_K1_AUTH_HEADER\|" -e "s\|__S_K1_UPSTREAM__\|$S_K1_UPSTREAM\|" /opt/kong.yml >/tmp/kong.yml && KONG_DECLARATIVE_CONFIG=/tmp/kong.yml exec /docker-entrypoint.sh kong docker-start'` |
| stub ready | `docker exec <stub> python -c 'import urllib.request as u; u.urlopen("http://127.0.0.1:8080/__requests", timeout=2)'` in a loop |
| Kong ready | 120 x 0.5 s: stop if not running; `docker exec <kong> bash -c 'exec 3<>/dev/tcp/127.0.0.1/8100; printf "GET /status/ready HTTP/1.0\r\n\r\n" >&3; grep -q " 200 " <&3'`. `/status/ready` is measured (run.sh:83); the bash form inside the image is UNVERIFIED |
| failure logs | `docker logs <kong> 2>&1 \| sed 's/Bearer [^" ]*/Bearer ***/g'`: a config error could quote the rendered header |
| stub mode key | a dummy, e.g. `Bearer demo-stub`; never read `OPENAI_API_KEY` in stub mode |
| exit | 0 only when ready, else non-zero |

bash 3.2 traps: no arrays expanded empty under `set -u` (use `${VAR:+...}` or `"$@"`, as run.sh:79), no `mapfile`, `declare -A`, `${x,,}`; do not take the exit status from `$?` in the trap.

Smoke run for the PR: four `curl --compressed -X POST` calls, one unknown sub-path for 404. `--compressed` matters on embeddings: `preserve` asks the upstream for gzip and a caller without it gets a cut reply from a gzip upstream (S-K1 review, follow-up :29-30; the current stub does not gzip).

### 5. About 2,000 rerank calls

- The 0.5 s gap is only in `_stream` (stub_openai.py:165-167). A non-streamed rerank has no delay. S-L1 streams cost about 1.5 s each (20 per model = about 1 minute).
- `RECORDS` grows by one base64 body per call (stub_openai.py:106-113). ESTIMATE: 2,040 calls x about 30 KB = about 60 MB. Not a problem, and nobody reads `/__requests` under up.sh. No new env or cap needed. (If a script ever streams rerank: `STUB_CHUNK_GAP_S=0`.)
- Two traps for the script owner, both from stub values that run.sh pins: `x-ratelimit-limit-tokens: 800009` (token pacing would throttle a stub run) and usage 7351/2467 per call (over 2,000 calls the estimated spend may pass `--budget-usd`). Pace and budget only with `--live`, or check the numbers against the script's prices.

## For the plan

- `stub_openai.py`: branch on `response_format.json_schema.name`, read with `isinstance` guards. `cited_answer`: stream the JSON split into >= 4 content deltas; non-stream: same JSON as `content`. Rerank name (script owner picks it): `content` = JSON with one score per sent id, non-streamed; take ids from the request, empty list if none found. Any other request: today's reply. Embeddings: `[0.1] * 1024`.
- The stub and the rerank script must agree on how ids appear in the request (for example the user message is JSON with `candidates: [{id, ...}]`). That format belongs to the script part.
- New files: `s_k1/kong-live.yml`, `s_k1/up.sh` (chmod +x). Do not edit `kong.yml`: run.sh:46-51 counts its lines.
- After the change run `bash backend/scripts/spikes/s_k1/run.sh` once: expect 13 PASS, 1 FAIL (`response_format`), as S-K1.md.
- Scripts send `model` in every chat body; the D4 route adds none and checks none.

## Decisions

- One config file with two placeholders, not two files.
- TLS verification by live-only env, not service fields.
- Status API not published; host has only `127.0.0.1:8100`.
- `up.sh` replaces a running set instead of failing.
- No `s-k1-hello` in the live config.

## Unverified

- kong-live.yml was not loaded; the regex paths, `Accept-Encoding:identity`, and the bash readiness line are not run. `up.sh stub` plus the smoke calls settles them.
- TLS verification, CA path, SNI and DNS to real `api.openai.com`. A free probe exists (`OPENAI_API_KEY=sk-invalid up.sh live`, expect OpenAI's 401 and not 502); it sends a request to the real provider, so it is the editor's or owner's call. A 401 alone does not prove verification is on; `docker exec <kong> grep -r proxy_ssl_verify /usr/local/kong` would show the directive.
- Whether OpenAI gzips SSE, and every OpenAI behaviour: no key.
