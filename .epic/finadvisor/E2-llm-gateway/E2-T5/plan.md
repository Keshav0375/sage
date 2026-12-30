# E2-T5 plan

Base: worktree `context/.runtime/sde/worktrees/E2-T5`, HEAD `b906a23`. Paths are relative to it. `P` =
`.epic/finadvisor/E2-llm-gateway/E2-T5/research/probe/combined/` (in sage). Where this plan and `research.md`
differ, this plan wins (see Decisions).

## Criteria

`render` = `tests/kong/test_render.py` (unit). `cases` = `tests/kong/http_cases.py`, run by
`tests/kong/check_kong.sh http` (integration). Rows 1-17 are the ticket's 17 boxes in order.

1. 401 without `apikey`, 200 from another container, `/v1/me` 404 -> `cases::case_auth`
2. Next key works when set, 401 when unset -> `cases::case_next_key`, `cases::case_no_next_key`
3. Offline 404 / answers; `kong config parse` on both variants -> `cases::case_offline_off`, `cases::case_auth` (on); `check_kong.sh config`
4. Stub 500: one request; stub sees the OpenAI header, never `apikey` (D15: all five routes) -> `cases::case_retries`, `cases::case_headers`
5. CHANGED (D11, D12), see For the PR -> `render::test_routes_and_plugins`, `::test_blank_key_exits_non_zero`, `::test_debug_log_level_refused`, `::test_compose_model_env` (D12); `check_kong.sh` greps parse output and Kong logs for the demo keys
6. Rate limit, 600 in three files -> `render::test_rate_limit`
7. `check_compose.sh` healthy with kong; fails on the key in api -> `tests/compose/check_compose.sh` (`check_states`, `openai_only_kong` and its leak self-test) (integration)
8. `tests/ci` passes; trivy scans the kong image -> `tests/ci/test_ci_workflow.py::test_trivy_scans_kong_image` (unit)
9. `kong-gate` needs every job -> `tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs` (unit)
10. No path filter, gate results, basics -> `test_workflow_rules.py::test_no_workflow_path_filter`, `::test_gate_results`, `::test_workflow_basics` (unit)
11. `kong-gate` is a required check on `master` and `main` -> after merge: a GitHub setting that only the owner sets (D3). Testable now: row 12
12. `kong-gate` in the list is a job id -> `tests/ci/test_branch_rules.py::test_required_checks_are_job_ids` (unit)
13. Equal next key renders no second credential -> `render::test_equal_next_key`
14. No Anthropic key -> `backend/tests/test_lifespan.py::test_starts_without_anthropic_key`, `test_settings.py::test_missing_db_password_fails_boot`, `::test_env_example_placeholder_rejected_for_every_secret`, `::test_voyage_key_loaded`, `test_model_lifecycle.py::test_missing_env_prints_one_line_with_names_and_exits_1`, `test_service_gate.py::test_demo_env_file_boots_settings_without_real_secrets` (unit)
15. CI green, `make test-integration` passes -> `make test-integration` (integration); `gh pr checks` on the PR, every job and gate read (D14)
16. arm64 build; `/status/ready` inside and outside; no `secret123` in logs -> `check_kong.sh config` (buildx), `cases::case_ready` plus the in-container check, `cases::case_probe` plus the log grep; admin API off (arch 06:110): `render::test_image_settings` plus the in-container port check
17. CHANGED (D11, D12), see For the PR -> `render::test_body_size`
18. (D11) `response_buffering: false`, chat `identity`, key-auth and rate-limiting loaded -> `render::test_routes_and_plugins`; `cases::case_sse`, `::case_headers`, `::case_rate_limit`
19. (D11, D13) Cap on all five routes; a 64-chunk batch passes -> `cases::case_size_cap`, `::case_batch`
20. (D13) Embeddings `Accept-Encoding: gzip`, gzip reply arrives whole -> `cases::case_gzip`
21. (D12, D15) Upstream certificate verified on all routes -> `check_kong.sh` TLS block with `cases::case_tls`; `render::test_image_settings`

## Edits (in order)

### A. Tests first

1. `backend/tests/test_lifespan.py`: replace the two client tests (`:25-46`) and `CUSTOM_BASE_URL` with `test_starts_without_anthropic_key`: `monkeypatch.delenv("ANTHROPIC_API_KEY")`, `app = await _enter_lifespan()`, assert `app.state.settings.anthropic_api_key is None` and `not hasattr(app.state, "llm_client")`. Keep the valkey test. (14)
2. `backend/tests/test_settings.py` (14):
   - drop `"ANTHROPIC_API_KEY"` from `REQUIRED_KEYS` (`:16`) and `SECRET_KEYS` (`:25`);
   - rename to `test_missing_db_password_fails_boot` (`:222`), remove and assert `DB_PASSWORD`;
   - add `KONG_ONLY_KEYS = {"OPENAI_API_KEY", "KONG_LLM_API_KEY", "KONG_LLM_API_KEY_NEXT", "KONG_OFFLINE_ROUTE_ENABLED", "OPENAI_UPSTREAM_URL", "KONG_LLM_RATE_LIMIT_PER_MINUTE", "ANSWER_MODEL", "DEGRADE_MODEL", "AUX_MODEL", "OFFLINE_MODEL"}`; exclude it at `:259` and `:330`; add `"KONG_LLM_HOST_PORT"` to `ports` (`:329`).
3. `backend/tests/test_model_lifecycle.py:165,177`: `DB_PASSWORD` instead of `ANTHROPIC_API_KEY`, in the env filter and the expected stderr. (14)
4. `backend/tests/test_service_gate.py:403`: delete the `anthropic_api_key` assert. (14)
5. `tests/ci/test_ci_workflow.py` (8, 16):
   - docstring names `ci-kong.yml`; `KONG = _read("ci-kong.yml")` in `FILES`; update the `job_block` message (`:51`);
   - `GATES` add `"kong-gate"`; `JOBS` add `"kong-config"`, `"kong-integration"`; not in `MOVED_JOBS`;
   - `:184` count 2 -> 3;
   - `test_move_has_no_path_skip` `:208-209`: search `"\n".join((BACKEND, SECURITY, COMPOSE))`, not `ALL`;
   - new `test_trivy_scans_kong_image`: `job_block("trivy")` has the lines `docker build -t finadvisor-kong:scan kong` and `image --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed finadvisor-kong:scan` (match to end of line);
   - new `test_kong_jobs_run_the_checks`: `kong-config` has `runs-on: ubuntu-24.04-arm`, `python -m unittest discover -s tests/kong -p "test_*.py"` and `bash tests/kong/check_kong.sh config`; `kong-integration` has `bash tests/kong/check_kong.sh http`.
6. `tests/ci/test_workflow_rules.py:21` add `"ci-kong.yml"` to `NEW_FILES` (message: "the PR workflows are missing"); `tests/ci/test_branch_rules.py:24` add `"kong-gate"` to `GATES`. (9, 10, 12)
7. `tests/kong/test_render.py` (new, stdlib `unittest`). Helper `render(**env)`: runs `["sh", "kong/entrypoint.sh", "render", <path in a new temp dir that does not exist yet>]` with `env={"PATH": ..., "OPENAI_API_KEY": "demo-openai-api-key", "KONG_LLM_API_KEY": "demo-kong-llm-key", **env}`; returns the process and the path; read with `json.loads`.
   - `test_routes_and_plugins` (5, 18, 20): offline on: five routes `~/llm/<name>$`, POST, service `retries` 0, `read_timeout` and `write_timeout` 65000 (P4, arch 06:109), `response_buffering` false; `key-auth` (`key_names ["apikey"]`, `hide_credentials` true, `key_in_query` false), `rate-limiting` and `request-transformer` on each; `ai-proxy` only on embeddings (`route_type preserve`, `header_value "{vault://env/fa-openai-auth}"`, `log_payloads` false); chat adds `Accept-Encoding:identity`, embeddings `gzip`; no `ip-restriction`, `tls_verify`, `preserve_host`; file mode 0600; template text has no key; the OpenAI key occurs only in the four chat `Authorization` adds.
   - `test_blank_key_exits_non_zero` (5): for `OPENAI_API_KEY`, `KONG_LLM_API_KEY`: unset, empty, spaces, `REPLACE_ME`, bad character; for a set `KONG_LLM_API_KEY_NEXT`: `REPLACE_ME`, bad character. Exit != 0, variable name in stderr, value not in output, no file.
   - `test_debug_log_level_refused`: `KONG_LOG_LEVEL=debug` exits != 0.
   - `test_rate_limit` (6): every route `policy local`, `minute` 600 when unset, env value when set; expected default = the `KONG_LLM_RATE_LIMIT_PER_MINUTE:` value in `docs/spikes/S-L1.md`, or 600 when `TBD`; `.env.example`, `docker-compose.yml` (`:-600}`) and `kong/entrypoint.sh` (`:-600}`) hold it.
   - `test_equal_next_key` (2, 13): equal, unset, blank -> one credential; different -> two.
   - `test_optional_blocks` (3): offline route only for exactly `true`; `OPENAI_UPSTREAM_URL` unset -> `https://api.openai.com` and no `upstream_url`; set -> both used; a bad URL exits != 0.
   - `test_body_size` (17, 19): embeddings `max_request_body_size` 1048576; Dockerfile has `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m` and `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m`; `docker-compose*.yml` and `tests/kong/docker-compose.stub.yml` contain no `KONG_NGINX_` and no `KONG_ADMIN_`.
   - `test_compose_model_env` (5, D12): cut the `kong` service block out of `docker-compose.yml` (from the line `  kong:` to the next non-blank, non-comment line indented two spaces or less); its stripped lines include exactly `ANSWER_MODEL: ${ANSWER_MODEL:-gpt-6.1-terra}`, `DEGRADE_MODEL: ${DEGRADE_MODEL:-gpt-6-luna}`, `AUX_MODEL: ${AUX_MODEL:-gpt-6-luna}`, `OFFLINE_MODEL: ${OFFLINE_MODEL:-gpt-6.2-sol}` and the literal `EMBED_MODEL: text-embedding-3-small`. Text only, no YAML package.
   - `test_image_settings` (16, 21): Dockerfile has the `FROM kong:3.9.5@sha256:f39e2df1...4683` line; the three `KONG_NGINX_PROXY_PROXY_SSL_*` values, `KONG_PROXY_ACCESS_LOG=off`, `KONG_ANONYMOUS_REPORTS=off`, `KONG_NGINX_LOCATION_ERROR_LOG="logs/error.log crit"`, `KONG_ADMIN_LISTEN=off`, `KONG_PROXY_LISTEN=0.0.0.0:8000`, `KONG_STATUS_LISTEN=0.0.0.0:8100`; exactly one `RUN` instruction, which contains `--only-upgrade login passwd` and `rm -rf /var/lib/apt/lists/*`; the `USER` lines are `root` then `kong`, with the `RUN` between them.
8. `tests/kong/stub_openai.py` (new): copy `backend/scripts/spikes/s_k1/stub_openai.py` and add only:
   - `_json`: `import gzip`; when `"gzip" in Accept-Encoding`, compress and send `Content-Encoding: gzip` (code in `research/combined.md` "Stub gzip addition");
   - `do_POST`, after the dict check: `if body.get("fail"): self._json(500, {"error": {"message": "stub 500"}}); return` (P1);
   - `main()`: when `STUB_TLS_CERT` is set, a second `ThreadingHTTPServer` on 8443 with `ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)` and `load_cert_chain(STUB_TLS_CERT, STUB_TLS_KEY)` in a daemon thread; same handler and `RECORDS`.
9. `tests/kong/docker-compose.stub.yml` (new): service `openai-stub` (`image: python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14`, multi-arch; `command: ["python", "-u", "/tests/stub_openai.py"]`; `volumes: ["./tests/kong:/tests:ro"]`); `kong.environment.OPENAI_UPSTREAM_URL: http://openai-stub:8080`.
10. `tests/kong/http_cases.py` (new, stdlib, runs inside the stub container: `python /tests/http_cases.py <case> [args]`, exit != 0 on failure). `ROUTES` = the five. Calls go to `kong:8000`; stub records via `127.0.0.1:8080/__requests` (`DELETE` before each case part).
    - Helper `post(route, body, key=..., headers=None, chunked=False, query="")`: `http.client` with `putrequest(..., skip_accept_encoding=True)`, `endheaders()`, then `send` inside `try/except OSError` so an early 413 is still read by `getresponse()`.
    - One body shape for all routes: `{"model":"text-embedding-3-small","input":"..."}` (the preserve route checks the model), padded to an exact size where needed.
    - `case_auth`: no and wrong `apikey` 401 and 0 stub requests; right key 200 on all five; `/v1/me` and `/llm/answer/x` 404.
    - `case_next_key`: both keys 200 on all five. `case_no_next_key`: next key 401, primary 200. `case_offline_off`: `/llm/offline` 404.
    - `case_retries`: `"fail": true` on all five: 500 and exactly 1 stub request each.
    - `case_headers`: all five, caller sends `Authorization: Bearer caller-value` and `Accept-Encoding: gzip`: stub sees `Bearer demo-openai-api-key`, no `apikey` header; chat `accept-encoding` is exactly `identity`, embeddings contains `gzip`.
    - `case_sse`: four chat routes, `"stream": true`, read line by line: first to last `data:` line >= 0.8 s apart.
    - `case_rate_limit` (limit 2): five calls per route: the first is 200 and at least one is 429 (holds across a minute boundary).
    - `case_size_cap`, all five: 1,048,576 bytes -> 200 and the stub got 1,048,576 bytes; 1,048,577 with Content-Length -> 413, 0 stub requests; 1,048,577 chunked (no Content-Length) -> 413, 0 stub requests.
    - `case_batch`, all five: 64 English inputs of about 2,840 characters plus `dimensions` 1024 (assert body 180,000 to 190,000 bytes): 200, stub got every byte.
    - `case_gzip`: embeddings with no `Accept-Encoding`, `identity`, `gzip`: read whole body, gunzip if `Content-Encoding: gzip`, parse, 1024 numbers (`P/gzclient.py`).
    - `case_ready`: poll `GET http://kong:8100/status/ready` up to 60 s until 200; a connection or DNS error counts as not ready.
    - `case_probe`: a normal call and a 1,048,577 byte Content-Length call (413), both with `?probe=secret123`; a 1,048,577 byte chunked call.
    - `case_tls <status> <stub-count>`: one small call on each of the five routes returns `<status>`; then the stub count is `<stub-count>`.
11. `tests/kong/check_kong.sh` (new, mode 100755, `set -euo pipefail`, args `config|http`, none = both, else exit 2).
    - Setup: `export OPENAI_API_KEY=demo-openai-api-key KONG_LLM_API_KEY=demo-kong-llm-key` (a caller's real key never reaches the stub); `unset` the other kong variables; `KONG_LLM_HOST_PORT="${KONG_LLM_HOST_PORT:-28100}"`; project `${COMPOSE_PROJECT_NAME:-fa-kong-check}`; `compose()` = `docker compose -p ... --env-file .env.integration -f docker-compose.yml -f tests/kong/docker-compose.stub.yml` (P2). `trap` removes the stack (`down -v`), the TLS containers, network, volume and temp dir.
    - `config`: `docker build -t fa-kong-check:local kong`; `docker buildx build --platform linux/arm64 kong/ || fail "arm64 build failed: needs an arm64 host or QEMU emulation"` (always run, never skipped); for offline `false` and `true`, with `KONG_LLM_API_KEY_NEXT` and no upstream URL, in one `docker run --rm --entrypoint sh`: `/opt/kong/entrypoint.sh render /tmp/k.yml && kong config parse /tmp/k.yml`; fail if the output holds a demo key.
    - `http`, stack A (offline true, next key): `compose up -d --build --wait kong openai-stub`; run `case_ready`, the in-container check `compose exec -T kong bash -c 'exec 3<>/dev/tcp/127.0.0.1/8100; printf "GET /status/ready HTTP/1.0\r\n\r\n" >&3; grep -q " 200 " <&3'` (no curl in the image, P3), then the admin port check `compose exec -T kong bash -c 'for p in 8001 8444 8002 8445; do if (exec 3<>/dev/tcp/127.0.0.1/$p) 2>/dev/null; then echo "admin port $p listens" >&2; exit 1; fi; done'` (the 8100 check before it proves the method connects), `case_auth`, `case_next_key`, `case_retries`, `case_headers`, `case_sse`, `case_size_cap`, `case_batch`, `case_gzip`, `case_probe`. Then, before any recreate, save `compose logs kong`: fail on `secret123` or any of the three demo keys; require `too large chunked body` (proof the log is captured).
    - Stack B (offline false, no next key): `up -d --wait kong`, `case_ready`, `case_offline_off`, `case_no_next_key`. Stack C (`KONG_LLM_RATE_LIMIT_PER_MINUTE=2`, offline true): `case_ready`, `case_rate_limit`. Grep B and C logs for demo keys too.
    - TLS block (plain `docker run` of `fa-kong-check:local`, built here if `config` did not run; so only the image's TLS env applies): network and volume; one-shot python image runs the `openssl` commands of `research/tls.md` "For the plan" step 1; TLS stub container with aliases `openai-stub` and `openai-wrong`, `tests/kong` at `/tests:ro`, `STUB_TLS_CERT=/tls/stub.crt`, `STUB_TLS_KEY=/tls/stub.key`; a fresh Kong (`docker run -d`, alias `kong`, offline true) per case. Each case in order: start Kong; `docker exec <tls stub container> python /tests/http_cases.py case_ready`; then `case_tls`; grep `docker logs`; remove that Kong before the next one starts, so the alias names one container.

      | case | `OPENAI_UPSTREAM_URL` | extra `-e` | `case_tls` | Kong log |
      |---|---|---|---|---|
      | untrusted | `https://openai-stub:8443` | none | `502 0` | `upstream SSL certificate verify error` |
      | trusted | `https://openai-stub:8443` | `KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/tls/ca.crt` | `200 5` | no `upstream SSL` |
      | wrong name | `https://openai-wrong:8443` | as trusted | `502 0` | `upstream SSL certificate does not match` |
12. `tests/compose/check_compose.sh` (7): `:39-46` add `KONG_LLM_HOST_PORT=38100`; `:131-135` add `48100`; `:61-63` drop `|kong` from the pattern and messages and add `grep -q '^FROM kong:3.9.5@sha256:' kong/Dockerfile || fail "kong pin missing"`; before the `RUNTIME` exit (`:78`) add `openai_only_kong`, `compose config --format json | openai_only_kong || fail ...`, and the self-test with `$WORK/leak.yml` (`services.api.environment.OPENAI_API_KEY: leak`, `-f docker-compose.yml -f "$WORK/leak.yml"`, fail if it passes), code in `research/repo-backend.md` "check_compose.sh"; `:89` add `"kong"` to `check_states`; `:119` message.

### B. Backend

13. `backend/src/config.py:101`: `anthropic_api_key: SecretStr | None = _env("ANTHROPIC_API_KEY", default=None)`. Keep the validators (`:201`, `:236`). (14)
14. `backend/src/main.py`: delete `import anthropic` (`:9`), the client, `app.state.llm_client` and the `llm_client_initialized` log (`:74-78`). Only readers are the replaced tests. (14)

### C. Kong image

15. `kong/Dockerfile` (new): `P/Dockerfile` without its probe comment line, plus the CVE fix:
    ```
    FROM kong:3.9.5@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
    # CVE-2026-150246: no rebuilt 3.9.5 image has the fixed login and passwd yet (2026-12-30).
    USER root
    RUN apt-get update \
        && apt-get install -y --no-install-recommends --only-upgrade login passwd \
        && rm -rf /var/lib/apt/lists/*
    USER kong
    COPY ... / ENV ... / ENTRYPOINT ...   (as in P/Dockerfile; its USER kong line moves up)
    ```
16. `kong/kong.yml.tmpl` (new): `P/kong.yml.tmpl` unchanged. (3, 5, 18, 20)
17. `kong/entrypoint.sh` (new, mode 100755): `P/entrypoint.sh` unchanged. (2, 5, 6, 13)

### D. Wiring

18. `docker-compose.yml`: header comment adds kong; delete `ANTHROPIC_*` (`:15-16`); new service after `valkey`:
    `build: ./kong`; `ports: ["127.0.0.1:${KONG_LLM_HOST_PORT:-8100}:8000"]`; `environment` (not `x-backend-env`): `OPENAI_API_KEY`, `KONG_LLM_API_KEY` with `:?set ... in .env`; bare `KONG_LLM_API_KEY_NEXT:`; `KONG_OFFLINE_ROUTE_ENABLED: ${...:-false}`; `OPENAI_UPSTREAM_URL: ${OPENAI_UPSTREAM_URL:-}`; `KONG_LLM_RATE_LIMIT_PER_MINUTE: ${...:-600}`; `ANSWER_MODEL: ${...:-gpt-6.1-terra}`, `DEGRADE_MODEL: ${...:-gpt-6-luna}`, `AUX_MODEL: ${...:-gpt-6-luna}`, `OFFLINE_MODEL: ${...:-gpt-6.2-sol}`; `EMBED_MODEL: text-embedding-3-small`. `healthcheck: ["CMD", "kong", "health"]`, interval 5s, timeout 5s, retries 10, start_period 10s. No `depends_on` from api, no `KONG_NGINX_*` and no `KONG_ADMIN_*`. Write the five model lines exactly as above. (5, 7)
19. `.env.example`: replace `:58-59` with a comment (only Kong holds the key; keys use `[A-Za-z0-9._-]`; `OPENAI_UPSTREAM_URL` is for the test stub, leave empty), `OPENAI_API_KEY=REPLACE_ME`, `KONG_LLM_API_KEY=REPLACE_ME`, `KONG_LLM_API_KEY_NEXT=`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `OPENAI_UPSTREAM_URL=`, `KONG_LLM_RATE_LIMIT_PER_MINUTE=600`, the four models; `KONG_LLM_HOST_PORT=8100` in the port block. No second `EMBED_MODEL` line.
20. `.env.integration`: replace `:30-31` with `OPENAI_API_KEY=demo-openai-api-key`, `KONG_LLM_API_KEY=demo-kong-llm-key`; add `KONG_LLM_HOST_PORT=18100` with the ports.
21. `.github/workflows/ci-kong.yml` (new): the skeleton of `research/repo-ci.md` "For the plan" (triggers, `permissions: contents: read`, concurrency, pinned checkout and setup-python SHAs, a timeout per job, no comment on job key lines), with one change: `kong-config` has `runs-on: ubuntu-24.04-arm`. (8-10, 16)

    | job | runner | runs |
    |---|---|---|
    | `changes` (`name: kong-changes`) | `ubuntu-24.04` | `ci_gate.py changed`, `fetch-depth: 0` |
    | `kong-config` | `ubuntu-24.04-arm` | `test_*.py`, `check_kong.sh config`; the only job that builds arm64, natively |
    | `kong-integration` | `ubuntu-24.04` | `check_kong.sh http` on the amd64 image |
    | `kong-gate` | `ubuntu-24.04` | `needs: [changes, kong-config, kong-integration]`, `if: always()`, `ci_gate.py results` |

    No test in `tests/ci` reads `runs-on` except the new assert of edit 5; the repo is public, so the arm runner label is available.
    On an amd64 machine the script builds the native image and still runs the arm64 buildx: Docker Desktop or OrbStack emulate it; plain Linux without QEMU/binfmt fails with the message of edit 11. It never skips.
22. `.github/workflows/ci-compose.yml:49`: `OPENAI_API_KEY: ci-unused-openai-key` and `KONG_LLM_API_KEY: ci-unused-kong-key` instead of `ANTHROPIC_API_KEY`.
23. `.github/workflows/ci-security.yml`, after `:108` in job `trivy` (stays `ubuntu-24.04`, so the image is built and scanned on amd64): step "Build and scan the Kong image": `docker build -t finadvisor-kong:scan kong`, then `"${RUNNER_TEMP}/trivy" image --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed finadvisor-kong:scan`. (8)
24. `.github/scripts/branch_rules.py:17`: add `"kong-gate"`. (11, 12)

### E. Docs

25. `docs/ci.md`: four workflows (intro, owner step note, PR gate time); rows `kong-changes`, `kong-config` (arm64 runner), `kong-integration`, `kong-gate`; trivy row also scans the kong image; under Security jobs add that `kong/Dockerfile` upgrades `login` and `passwd` (CVE-2026-150246) until a rebuilt base exists; `.trivyignore` stays "no entries"; add the kong scan command; `ci_gate.py changed` is now used by `ci-kong`; `kong-gate` in Required checks and in the owner step.
26. `docs/repo-layout.md`: kong in the local stack (`:19`), `ci-kong.yml` (`:20`), rows for `kong/` and `tests/kong/`.
27. `README.md`: service list `:13-16`, "LLM access" row `:25` (model calls go through Kong `/llm/*`), quick start `:34` (fill `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, any demo value; kong exits on `REPLACE_ME`), port list `:41-43` adds `KONG_LLM_HOST_PORT` 8100.

## Also touched

- Config and env: `docker-compose.yml`, `.env.example`, `.env.integration`. An existing dev `.env` needs the two new keys, or `up` and `down` both fail.
- CI: `ci-kong.yml`, `ci-security.yml`, `ci-compose.yml`, `branch_rules.py`.
- Pinned lists: `test_settings.py` key sets, `test_ci_workflow.py` `GATES`/`JOBS`/scan count, `test_workflow_rules.py` `NEW_FILES`, `test_branch_rules.py` `GATES`.
- Docs: `docs/ci.md`, `docs/repo-layout.md`, `README.md`.
- Not changed: `.trivyignore`, `ci_gate.py`, `backend/tests/conftest.py`, `check_image.sh`, `pyproject.toml` and locks, `Makefile`, `ci-backend.yml`, `docs/spikes/S-L1.md`.

## For the PR

`ship.py` writes a fixed PR body, so the executor posts this section as a PR comment (`gh pr comment`).

- Criterion 5 changed (D11, D12): `ai-proxy` is only on `/llm/embeddings`; the four chat routes are plain services with `key-auth`, `rate-limiting` and `request-transformer`. "No OpenAI key value in the rendered file" is now "not in the template, image, git, logs or parse output": the rendered `/tmp/kong.yml` (0600, inside the container) holds it.
- Criterion 17 changed (D11, D12): `max_request_body_size` 1,048,576 is only on the embeddings `ai-proxy`; the cap for all five routes is `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m` in `kong/Dockerfile`.
- Extended: criterion 4 on all five routes (D15); criterion 16's log check also sends over-cap requests.
- CVE-2026-150246 is fixed by one `apt-get` step in `kong/Dockerfile`, no `.trivyignore` entry (decision.md, "E2-T5 plan").
- Only a stub proved this. Real OpenAI is UNVERIFIED (E9).
- Owner step for `kong-gate` (D3, criterion 11), after `ci-kong.yml` is on `master` and one green run:
  ```
  python3 .github/scripts/branch_rules.py
  gh api repos/Keshav0375/FinAdvisor/branches/master/protection
  gh api repos/Keshav0375/FinAdvisor/branches/main/protection
  ```
  It sets both branches and the other gates. From then a PR into `main` needs `ci-kong.yml` in its merge result. Paste the output in the PR.

## Commands to prove it

From `/Users/keshav/Projects/sage` (Bash timeout 600000). Each line is complete and runs by itself:

```
python3 -I factory/sde/scripts/worktree.py run E2-T5 -- sh -c 'cd backend && poetry install --with dev'
python3 -I factory/sde/scripts/worktree.py run E2-T5 -- sh -c 'cd backend && poetry run pytest -q tests/test_lifespan.py tests/test_settings.py tests/test_model_lifecycle.py tests/test_service_gate.py'
python3 -I factory/sde/scripts/worktree.py run E2-T5 -- sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'
python3 -I factory/sde/scripts/worktree.py run E2-T5 -- sh -c 'cd backend && set -a && . ../.env.integration && set +a && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'
python3 -I factory/sde/scripts/worktree.py run E2-T5 -- bash scripts/check_no_litellm.sh
python3 -I factory/sde/scripts/worktree.py run E2-T5 -- make test-unit
python3 -I factory/sde/scripts/worktree.py run E2-T5 --slot integration -- make test-integration
python3 -I factory/sde/scripts/worktree.py run E2-T5 -- python3 -m unittest discover -s tests/ci -p 'test_*.py'
python3 -I factory/sde/scripts/worktree.py run E2-T5 -- python3 -m unittest discover -s tests/kong -p 'test_*.py'
python3 -I factory/sde/scripts/worktree.py run E2-T5 --slot compose -- bash tests/kong/check_kong.sh
python3 -I factory/sde/scripts/worktree.py run E2-T5 --slot compose -- tests/compose/check_compose.sh
python3 -I factory/sde/scripts/worktree.py run E2-T5 -- sh -c 'docker run --rm -v "$PWD:/w:ro" aquasec/trivy:0.77.0 fs --scanners vuln,misconfig --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed /w'
python3 -I factory/sde/scripts/worktree.py run E2-T5 -- sh -c 'docker build -t finadvisor-kong:scan kong && docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:0.77.0 image --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed finadvisor-kong:scan'
```

After the PR is open: `gh pr checks <n> --repo Keshav0375/FinAdvisor`.

## Out of scope

`langfuse-tracer` and `kong-plugin` job (E2-T15); `X-FA-*` stripping (E2-T16); Kong on AWS, 6000 rate, keepalive (E7); gateway code, `KONG_LLM_BASE_URL`, removing the anthropic package and settings (E2-T6); the api's `EMBED_MODEL` (E2-T8, which changes the compose line and so also `test_compose_model_env`); live OpenAI (E9); ADR-054 addendum (sage change after the run, D13).

## Decisions

1. CVE-2026-150246: fixed in the Dockerfile; replaces research Decision 10 and its "no `RUN`" (decision.md, last E2-T5 line).
2. Because of that `RUN`, `kong-config` (the arm64 build) runs on `ubuntu-24.04-arm`; no QEMU action. `kong-integration` stays amd64, so CI runs both architectures.
3. HTTP cases are in one Python file, not curl in bash: chunked, early 413, SSE timing and gzip decode need it, and the Kong and python images have no curl. A new file the ticket does not name.
4. TLS, size cap, batch, headers and retries run on all five routes (research ran TLS on two).
5. Draft `kong.yml.tmpl` and `entrypoint.sh` are taken unchanged, including the refusal of `KONG_LOG_LEVEL=debug` (research Decision 5).
6. The `Content-Type` rewrite on embeddings is not taken (research Decision 13).
7. Rate default 600 (D3, D15; S-L1 says TBD).
