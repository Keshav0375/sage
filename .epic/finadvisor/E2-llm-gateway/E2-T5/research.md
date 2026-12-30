# E2-T5 research: Kong model egress `/llm/*` in compose

Base: worktree `context/.runtime/sde/worktrees/E2-T5`, HEAD `b906a23` = `origin/master`. Code paths are relative to it.
Parts in `research/`: `kong-config.md` (KC), `size-cap.md` (SC), `tls.md` (TLS), `combined.md` (CB), `repo-backend.md`
(RB), `repo-ci.md` (RC). `P` = `research/probe/combined/`. **Measured** = run on `kong:3.9.5` against a stub with demo
keys, raw output under `research/probe/`. No real OpenAI call was made.

The draft `kong/` files are `P/Dockerfile`, `P/kong.yml.tmpl`, `P/entrypoint.sh`. They were built and run together (CB).

## Criteria

Line = line of the ticket file. "Changed" = the spike decisions win over the ticket text.

| # | Line | Criterion | Status |
|---|---|---|---|
| 1 | 70 | 401 without `apikey`, 200 with it from another container, `/v1/me` 404 | as written |
| 2 | 71 | next key works when set, 401 when unset | as written |
| 3 | 72 | offline route 404 / answers; `kong config parse` on both variants | as written |
| 4 | 73 | stub 500: exactly one request; stub sees the OpenAI auth header, never `apikey` | extended, D15: on all five routes |
| 5 | 74 | `test_routes_and_plugins`, `test_blank_key_exits_non_zero` | **changed**, D11/D12: `ai-proxy` only on embeddings; the four chat routes have `request-transformer` (reason: `ai-proxy` chat shuffles the `response_format` key order, S-K1 row 2). "No OpenAI key in the rendered file" becomes "not in the template, image, git, log or parse output" (reason: `request-transformer` cannot read the vault) |
| 6 | 75 | `test_rate_limit`, default equal in three files | as written; 600, because S-L1 says TBD (D15) |
| 7 | 76 | `check_compose.sh` healthy with kong; fails if `OPENAI_API_KEY` is on api | as written |
| 8 | 77 | `tests/ci` passes; `test_trivy_scans_kong_image` | as written |
| 9 | 78 | `test_gate_needs_all_jobs` with `kong-gate` | as written |
| 10 | 79 | `test_no_workflow_path_filter`, `test_gate_results`, `test_workflow_basics` | as written |
| 11 | 80 | `kong-gate` is a required check on `master` and `main` | **owner step**, D3: the factory adds it to the list and documents the command |
| 12 | 81 | `test_required_checks_are_job_ids` | as written |
| 13 | 82 | `test_equal_next_key` | as written |
| 14 | 83 | backend tests pass with no Anthropic key | as written |
| 15 | 84 | CI green; `make test-integration` passes | as written; needs the trivy decision (Decision 10) |
| 16 | 85 | arm64 build; `/status/ready` inside and from another container; no `secret123` in the logs | extended: the log check also sends an over-cap request (Decision 8) |
| 17 | 86 | `test_body_size` | **changed**, D11/D12: `max_request_body_size` 1,048,576 only on the embeddings `ai-proxy`; the cap is the Dockerfile's `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m` (reason: 1.5 MB passed the plugin setting, S-K1) |
| 18 | D11 | chat: `response_buffering: false`, `Accept-Encoding: identity`; `check_kong.sh` loads key-auth and rate-limiting | new |
| 19 | D11, D13 | size cap proven on all five routes; a full 64-chunk batch fits | new |
| 20 | D13 | embeddings: `Accept-Encoding: gzip`, a gzip stub reply arrives whole | new |
| 21 | D12, D15 | upstream certificate verified on all routes, proven in `check_kong.sh` | new |

## Code today

- No `kong/`, `tests/kong/` or `ci-kong.yml`. Start: `backend/scripts/spikes/s_k1/` (`kong-live.yml`, `up.sh:63-65` TLS
  values, `up.sh:100-102` in-container render, `stub_openai.py`, which sends no gzip).
- Anthropic: `backend/src/config.py:101` required key; `backend/src/main.py:9`, `:74-78` unused client;
  `docker-compose.yml:15-16`; `.env.example:58-59`; `.env.integration:30-31`.
- Pinned backend tests: `backend/tests/test_lifespan.py:26,40`; `test_settings.py:15-25,69-75,222-249,252-267,324-340`;
  `test_model_lifecycle.py:162-177`; `test_service_gate.py:403`.
- `tests/compose/check_compose.sh:61-62` rejects a kong image (the ticket says 58); `:39-46` and `:131-135` env files;
  `:89` `check_states`; `:41` already turns `=REPLACE_ME` into a valid demo value.
- CI: `.github/scripts/ci_gate.py` has `changed` (`:26-45`) and `results` (`:48-63`); no workflow uses `changed` yet and
  `ci-backend.yml` has no `changes` job. Trivy: `ci-security.yml:101-108`. Compose teardown env: `ci-compose.yml:35-49`.
  Required list: `.github/scripts/branch_rules.py:17`. `.trivyignore` has no entry.

## Arch rules

- Kong serves `/llm/*` only, 404 for any other path, internal only, no `ip-restriction` (06 6.5, 08 8.3, ADR-070).
- `key-auth` with `hide_credentials: true`; "The header that carries the key is TBD; E2-T5 sets it" (06:105): `apikey`.
- Retries 0; read and write 65,000 ms; `response_buffering=false` (06:109). `rate-limiting` `local`, a loop guard (06:107).
- Status listener 8100, admin API off (06:110). Host 8100 maps to container 8000 in compose, local only (06:138).
- CI runs `kong config parse` on every variant (06:108); Trivy scans the kong image (15 15.2). "No bodies, no query
  strings" in gateway logs (06:92).
- Arch text that D11 to D15 replace: `ai-proxy` on every route (06:94-101), "env vault reference" for the key on chat
  routes (06:108), 1 MB by `max_request_body_size` (06:106). The ADR-054 addendum is a sage change after the run (D13).
- `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s` and the rate 6000 (06:139) belong to E7-T8, not to this image.

## Library facts

Kong OSS 3.9.5, `kong@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683`: a multi-arch index with
`linux/amd64` and `linux/arm64/v8`; base `USER kong`, `HEALTHCHECK kong health` (KC). Source copies: `research/probe/*/src/`.

- **Plugin order** (higher runs first): key-auth 1250 (`plugins-key-auth-handler.lua:22`), rate-limiting 910
  (`plugins-rate-limiting-handler.lua:57`), request-transformer 801 (`plugins-request-transformer-handler.lua:7`),
  ai-proxy 770 (`plugins-ai-proxy-handler.lua:4`).
- **`apikey`**: `hide_credentials` clears it (`plugins-key-auth-handler.lua:145-147`). Measured: the stub never saw it on
  either route kind.
- **request-transformer** runs remove, then replace, then add-if-absent (`plugins-request-transformer-access.lua:170-208`),
  so remove + add always gives our value. Measured: a caller `Authorization` is replaced on all five routes. Its fields
  are not `referenceable`, so no vault.
- **Accept-Encoding, chat**: the stub got `identity` whatever the caller sent (measured).
- **Accept-Encoding, embeddings**: `ai-proxy` runs later and sends `gzip, identity` upstream (`openai.lua:186`), but it
  decides about inflating from the request header already rewritten (`parse-request.lua:30-31`). With `gzip` set there the
  reply is whole for every caller; with none or `identity` it is cut with status 200 (measured). A caller that asks for
  no gzip still gets gzip.
- **Size cap** (SC, CB, measured, all five routes): nginx `client_max_body_size 1m` at http level lets exactly 1,048,576
  bytes through and answers 413 with 0 upstream calls above it, with Content-Length, chunked and
  `Expect: 100-continue`. An oversize call without `apikey` gets 413, not 401.
  `KONG_NGINX_LOCATION_CLIENT_MAX_BODY_SIZE` is **not** a cap for chunked bodies.
- **TLS** (TLS, CB, measured, chat and embeddings): Kong's default accepts an untrusted upstream (200). With the three
  nginx-wide settings: untrusted 502 and 0 requests, wrong name 502 and 0, trusted 200, plain http still 200. A service
  `tls_verify: false` overrides them (`runloop/upstream_ssl.lua:44-51`).
- **Key in output** (KC, measured): `KONG_LOG_LEVEL=debug` logs the OpenAI key. A duplicate consumer key is printed by the
  parse error. At notice level the three demo keys were found 0 times in all 20 saved logs (CB).
- **Query string in logs** (CB, measured): only the 413 with Content-Length logs it.
  `KONG_NGINX_LOCATION_ERROR_LOG="logs/error.log crit"` brings it to 0 and keeps the TLS, timeout and refused lines.
- **Anonymous reports** (CB): default `on`, hourly to `kong-hf.konghq.com` with TLS verification off
  (`reports.lua:82,176`); holds host name and counters, no request data. `off` works (measured).
- **Compose** v5.1.2 (CB, measured): `up postgres` does not build or start kong; a missing or empty `:?` key fails
  `config` and `down`; an empty `KONG_LLM_API_KEY_NEXT` arrives empty; a build-only service has no `image:` line.

**Full embeddings batch.** 64 inputs (`backend/src/config.py:150`) of at most 512 tokens (arch 05:36, 05:89; E4-T2
`CHUNK_MAX_TOKENS`), body `model`, `input`, `dimensions` (E2-T8 ticket:24), measured with cl100k_base: English
**182,078 bytes**, other natural text 49 to 197 KB, worst natural text with escaped non-ASCII 358,270 bytes. The cap of
1,048,576 is 5.7 times the English batch. No chunker or content length limit exists yet, so "under 32 bytes per token"
is an ASSUMPTION; 64 chunks of only spaces would be 4.2 MB and get 413.

## Files to change

**New**
| File | Content |
|---|---|
| `kong/Dockerfile` | `P/Dockerfile` without its second comment line (it names probe scripts); no `RUN` |
| `kong/kong.yml.tmpl` | `P/kong.yml.tmpl` |
| `kong/entrypoint.sh` | `P/entrypoint.sh`, mode 100755 |
| `tests/kong/stub_openai.py` | copy of the merged spike stub, plus gzip in `_json` when asked (code in CB "Stub gzip addition") and a TLS listener on 8443 when `STUB_TLS_CERT` is set (TLS "For the plan") |
| `tests/kong/docker-compose.stub.yml` | stub service, `OPENAI_UPSTREAM_URL=http://openai-stub:8080` on kong |
| `tests/kong/test_render.py`, `tests/kong/check_kong.sh` | see Tests |
| `.github/workflows/ci-kong.yml` | skeleton in RC; the `changes` job needs `name: kong-changes` |

**Changed**
| File:line | Change |
|---|---|
| `docker-compose.yml:15-16`, new service, header `:2` | delete `ANTHROPIC_*`; add `kong` (env list and style in RB "Compose facts"), `EMBED_MODEL: text-embedding-3-small` literal, the four `*_MODEL` kept for T15 (D12), no `KONG_NGINX_*` key |
| `.env.example:40,57-59` | delete `ANTHROPIC_*`; add the kong keys of RB "For the plan" |
| `.env.integration:5-7,30-31` | delete `ANTHROPIC_*`; add the demo keys and `KONG_LLM_HOST_PORT=18100` |
| `backend/src/config.py:101` | `SecretStr \| None`, `default=None`; keep the validators at `:201`, `:236` |
| `backend/src/main.py:9,74-78` | delete the import, client, `app.state.llm_client` and its log line |
| `backend/tests/test_lifespan.py:26,40` | one `test_starts_without_anthropic_key` |
| `backend/tests/test_settings.py:15-25,222-249` | drop the key from both lists; `test_missing_db_password_fails_boot` |
| `backend/tests/test_settings.py:259,329-330` | `KONG_ONLY_KEYS` (10 names in RB item 6) in both; `KONG_LLM_HOST_PORT` in `ports` |
| `backend/tests/test_model_lifecycle.py:165,177` | `DB_PASSWORD` instead |
| `backend/tests/test_service_gate.py:403` | delete the assert |
| `tests/compose/check_compose.sh` | `:39-46` port 38100, `:131-135` port 48100, `:61-62` allow kong and require `^FROM kong:3.9.5@sha256:` in `kong/Dockerfile`, `:89,119` add `kong`; before `:78` the check `openai_only_kong` and its self-test (code in RB) |
| `.github/workflows/ci-compose.yml:49` | two dummy keys instead of `ANTHROPIC_API_KEY` |
| `.github/workflows/ci-security.yml:108` | after it: build and scan `finadvisor-kong:scan` (code in RC) |
| `.trivyignore` | CVE-2026-150246 with reason and `exp:2027-01-29` (Decision 10) |
| `.github/scripts/branch_rules.py:17` | add `"kong-gate"` |
| `tests/ci/test_ci_workflow.py` | `:25-29` read `ci-kong.yml`; `:40-41` `GATES` and `JOBS` (not `MOVED_JOBS`); `:51` message; `:184` 2 to 3; `:208-209` check only the three older files; new `test_trivy_scans_kong_image` and job command asserts |
| `tests/ci/test_workflow_rules.py:21`, `tests/ci/test_branch_rules.py:24` | `"ci-kong.yml"` in `NEW_FILES`; `"kong-gate"` in `GATES` |
| `docs/ci.md` | lines in RC "Other files", with the owner command |
| `docs/repo-layout.md:19,20,23` | kong in the stack, `ci-kong.yml`, rows for `kong/` and `tests/kong/` |
| `README.md:13-16,25,34,41-43` | not in the ticket, but its quick start tells the user to fill `ANTHROPIC_API_KEY`; name the two new keys and the port |

**Not changed**: `backend/tests/conftest.py:28`, `backend/tests/docker/check_image.sh`, `backend/pyproject.toml` and lock,
`TestAnthropicBaseUrl` (all until E2-T6); `Makefile`; `ci-backend.yml`; the api's `EMBED_MODEL` (E2-T8);
`docs/spikes/S-L1.md` (its format is pinned); `CLAUDE.md`; integration test counts in `test_service_gate.py`.

## Tests

`tests/kong/test_render.py` (stdlib `unittest`; runs `sh kong/entrypoint.sh render <tmp>.yml` with an explicit `env`; reads
the result with `json`, because the template body is JSON):

| Test | Asserts | Criteria |
|---|---|---|
| `test_routes_and_plugins` | offline on: five routes, exact path, POST, `retries: 0`, `response_buffering: false`; key-auth (`hide_credentials`, `key_in_query: false`) and rate-limiting on each; request-transformer on each; `ai-proxy` only on embeddings; chat `identity`, embeddings `gzip`; no `ip-restriction`, `tls_verify` or `preserve_host`; output mode 0600; no key in the template; the OpenAI key only in the four chat `Authorization` adds, embeddings holds the vault reference | 5, 18, 20, 21 |
| `test_blank_key_exits_non_zero` | unset, empty, spaces, `REPLACE_ME`, bad character: exit not 0, the name on stderr, the value not, no file | 5 |
| `test_rate_limit` | `local`, 600 when unset, env value when set; 600 equal in `.env.example`, compose and entrypoint; S-L1 says TBD | 6 |
| `test_equal_next_key` | equal, unset, blank: one credential; different: two | 2, 13 |
| `test_body_size` | embeddings `max_request_body_size` 1048576; Dockerfile has cap `1m` and buffer `1m`; no compose file sets a `KONG_NGINX_` key | 17, 19 |
| `test_optional_blocks` | offline only for exact `true`; upstream URL unset and set; bad URL refused | 3 |
| `test_image_settings` | Dockerfile has the index digest, the three `PROXY_SSL` lines, access log off, reports off, the location error log, `USER kong`, no `RUN` | 16, 21 |
| `test_debug_log_level_refused` | exit not 0 | 5 |

`tests/kong/check_kong.sh`. `config`: build, `docker buildx build --platform linux/arm64 kong/`, then render and
`kong config parse` inside the container with offline false and true, with a next key and without an upstream URL; fail if
the output holds a demo key. `http`: compose with the stub, own project name and host port; every call from the stub
container; `DELETE /__requests` before each case:

| Case | Expect | Criteria |
|---|---|---|
| no or wrong `apikey`; right one on five routes; `/v1/me`, `/llm/answer/x` | 401; 200; 404 | 1 |
| next key set / unset | 200, 200 / 200, 401 | 2 |
| offline false / true | 404 / 200 | 3 |
| stub answers 500, chat and embeddings | one stub request | 4 |
| headers at the stub, all five routes | `Bearer demo-openai-api-key`, no `apikey`; a caller `Authorization` is replaced; chat `identity` though the caller sent gzip | 4, 18 |
| SSE on chat | first to last `data:` line spread in time | 18 |
| low rate limit | the next call gets 429 | 18 |
| 1,048,576 bytes; 1,048,577 with Content-Length; the same chunked; all five routes | 200 with all bytes; 413 and 0 requests; 413 and 0 requests | 19 |
| a 64 x 512-token embeddings batch, about 182 KB | 200 | 19 |
| embeddings, caller sends no `Accept-Encoding`, `identity`, `gzip`; stub gzips | body decodes to 1024 numbers (a status check alone misses the cut reply) | 20 |
| TLS: untrusted; trusted; wrong name; on answer and embeddings | 502, 0 requests, log `certificate verify error`; 200; 502, 0 requests, log `does not match` | 21 |
| `/status/ready` in the container and at `kong:8100` | 200 | 16 |
| `?probe=secret123` on a normal call **and** on a 1,048,577 byte Content-Length call | not in `docker compose logs kong`, and no demo key there | 5, 16 |

**TLS proof with a plain-http stub.** The stub also listens with TLS on 8443. `openssl` in a throwaway stub container makes
a test CA and a server certificate in a docker volume (commands in TLS "For the plan"), so no key reaches git. Kong runs
by plain `docker run` of the built image with `OPENAI_UPSTREAM_URL=https://openai-stub:8443`: with the image's own
settings it must refuse; only the trusted and wrong-name cases add
`-e KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/tls/ca.crt`. If the Dockerfile lines go missing, the untrusted case
returns 200 and the check fails (measured, `tls/probe.out` c01).

Existing suites: the backend tests in "Files to change", `python3 -m unittest discover -s tests/ci`,
`tests/compose/check_compose.sh`, `make test-integration`.

## Same-file risk

E2-T5 runs alone (wave 1), so nothing collides now. Later owners: `kong/`, `ci-kong.yml`, `KONG_ONLY_KEYS` E2-T15; the
compose `EMBED_MODEL` line E2-T8; the remaining Anthropic code E2-T6. `check_compose.sh` and `test_settings.py` are edited
by most later tickets: keep the edits small.

## Decisions

1. **Routes.** Chat: plain service + key-auth, rate-limiting, request-transformer. Embeddings: the same plus `ai-proxy`
   `preserve` (D11, D15). Measured together (CB).
2. **Size cap: `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m` (1,048,576 bytes) in `kong/Dockerfile`.** One line covers all
   routes, later ones too, and stops a chunked body at the cap. `request-size-limiting` was also measured: it caps, but
   answers 417 to `Expect: 100-continue`, writes a whole chunked body to disk first and must be repeated per route. Keep
   the cap at or below `max_request_body_size`, or `ai-proxy` cannot read a chunked body.
3. **Certificate check: three nginx-wide `ENV` lines in `kong/Dockerfile`** (`PROXY_SSL_VERIFY=on`, `TRUSTED_CERTIFICATE=
   /etc/ssl/certs/ca-certificates.crt`, `VERIFY_DEPTH=5`). They cover plain services and `ai-proxy`. Per-service
   `tls_verify` needs the CA certificates copied into the config and does not parse with an http stub.
4. **OpenAI key.** The entrypoint renders it inside the container to `/tmp/kong.yml`, `umask 077`, mode 0600, owner `kong`.
   Embeddings uses the env vault (`FA_OPENAI_AUTH`). Kong's own `dbless.lmdb` copy is 0600 too. The key is in the
   container env by design. The entrypoint checks every value before it writes and never prints one.
5. **The entrypoint refuses `KONG_LOG_LEVEL=debug`**, because that level logs the key (measured). Not in the ticket.
6. **Accept-Encoding**: remove + add in request-transformer, `identity` on chat, `gzip` on embeddings (D11, D13).
7. **`key_in_query: false`**: the consumer key is never accepted in a URL.
8. **`KONG_NGINX_LOCATION_ERROR_LOG="logs/error.log crit"`**: without it a 413 logs the query string (measured), which
   breaks 06:92 and the intent of criterion 16. `KONG_LOG_LEVEL=crit` was rejected, because it hides TLS failures.
9. **`KONG_ANONYMOUS_REPORTS=off`**: the container with the OpenAI key makes no unverified call to a third party.
10. **Trivy.** The pinned base has HIGH CVE-2026-150246 (`login`, `passwd`; fix available; local scan in RC), and `trivy`
    is a required check today, so the ticket cannot merge without an answer. `docs/ci.md:56` prefers a digest bump, but no
    rebuilt 3.9.5 image exists (read 2026-12-30). Use the exception that `docs/ci.md:52-53` allows: `.trivyignore` with
    the reason and a 30-day expiry. First check at build time for a new digest and prefer it. This accepts a known HIGH
    finding for 30 days in the image that holds the key, so the PR text and the ticket's follow-ups must name it. The
    alternative (`apt-get` upgrade in the Dockerfile) needs emulation for arm64.
11. **`ci-kong.yml` has the `changes` job and path skip.** Ticket and arch 14.3.1 ask for it; D1 and D2 cover only the
    older workflows. `ci_gate.py` stays as it is.
12. **`kong-gate` as a required check is an owner step** (D3). Until then the executor waits for it (D14).
13. **Not taken:** the `Content-Type` rewrite on embeddings (CB gap 3). With `text/plain` another model passes the check,
    but only our own client holds the consumer key and the chat routes do not pin a model either. The two-entry fix is in
    CB if a reviewer wants it.

## Unverified

| Point | State, demo value |
|---|---|
| Real OpenAI: certificate chain against the bundle, gzip, SSE, auth | stub only, `OPENAI_API_KEY=demo-openai-api-key`, `KONG_LLM_API_KEY=demo-kong-llm-key`; live run is E9 |
| The final `tests/kong/` files, the stub's own 8443 listener, the real compose file | to prove in build (the probes used scratch copies) |
| arm64 build on the amd64 runner without emulation; amd64 image natively | to prove in build (the reverse build was measured, amd64 ran under emulation) |
| Trivy on the built image, and `trivy fs` on `kong/Dockerfile`, in CI | to prove in build (only the base image was scanned) |
| Bytes per token of real chunks | ASSUMPTION, no chunker yet (E4-T2) |
| What the location error log also hides | any error below crit while a request is still in `location /`; inferred, not measured |
| A 413 seen by httpx before the body is sent | not measured, a point for E2-T6 and E2-T8 |
| `OPENAI_UPSTREAM_URL` with http sends the key in clear text | by design for the stub; it must stay unset outside tests |
