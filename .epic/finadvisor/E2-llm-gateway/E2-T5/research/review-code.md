verdict: PASS
sha: 037c40356f6295c173d5a9f2dd13f0cc8d119d22

No blocker and no fix. Paths are relative to the worktree. `R` = tests/kong/test_render.py, `H` = tests/kong/http_cases.py, `K` = tests/kong/check_kong.sh.
"HTTP" after a row means the test is in H/K `http` or check_compose.sh: I read it and did not run it.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | tests/ci/test_ci_workflow.py:224 | `test_kong_jobs_run_the_checks` uses `assertIn` on the job block, so a commented-out command still passes | the `check_kong.sh http` run line or the unittest run line commented out in ci-kong.yml: 71 tests OK. Deleting the line does fail it. Source: plan edit 5; `test_trivy_scans_kong_image` already guards comments | use its `not_comment` prefix and `assertRegex` for the three commands |
| note | tests/kong/http_cases.py:142 | `case_retries` cannot see `retries`: by nginx default an upstream HTTP 500 is not retried (from nginx behaviour, not run) | `retries: 5` would still give one stub request. Criterion 4 is written this way, and R:80 does fail on `retries: 1` | none needed; a connection-error case would test it |
| note | tests/kong/test_render.py:162 | the unit test reads `docs/spikes/S-L1.md`, but `ci_gate.py changed` skips the kong jobs for a docs-only PR | the E9 live run writes a number other than 600 over `TBD` in a docs-only PR: it merges green and the next non-docs PR fails `kong-config` (the equality is ticket-mandated) | E9 changes the three defaults in the same PR |
| note | kong/entrypoint.sh:48 | the `OPENAI_UPSTREAM_URL` check accepts a non-numeric port and an empty host (render rc 0) | wrong only for a mistyped test-stub URL, which should then fail at Kong start (not run). Test-only knob, unset in AWS | accept, or require `host(:digits)?` |
| note | kong/entrypoint.sh:20 | only the exact `REPLACE_ME` is refused; lower-case `replace_me` renders (Settings treats placeholders case-insensitively) | `KONG_LLM_API_KEY=replace_me` becomes the consumer key. The ticket names `REPLACE_ME` only | none required |
| note | tests/kong/test_render.py:80 (criteria 5, 17) | criteria 5 and 17 changed by D11/D12: `ai-proxy` only on embeddings, the rendered /tmp/kong.yml holds the OpenAI key, the chat cap is `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE` | the ticket text no longer matches; decision.md wins | post the plan's "For the PR" comment |
| note | .github/scripts/branch_rules.py:17 (criterion 11) | `kong-gate` as a required check is an owner step after merge (D3) | auto-merge does not wait for `kong-gate` until then | executor checks it (D14) |
| note | kong/Dockerfile:11 | arch 6.5/6.6 `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s` and the 6000 limit are not set | only matters behind the AWS ALB; plan out of scope (E7) | E7-T8 |

## The 21 plan rows

| row | code | test |
|---|---|---|
| 1 auth 401/200, /v1/me 404 | kong/kong.yml.tmpl:14-17,48-51 (key-auth, exact paths) | H:104 `case_auth` (HTTP) |
| 2 next key | kong/entrypoint.sh:34-36,64; kong.yml.tmpl:6-8 | H:120 `case_next_key`, H:126 `case_no_next_key` (HTTP); R:178 |
| 3 offline 404/on; parse both | kong/entrypoint.sh:71; K:66-80 | H:135 `case_offline_off`, H:104 (HTTP); `check_kong.sh config` run: ok for false and true |
| 4 one request on 500; no apikey upstream | kong.yml.tmpl:13,47 retries; hide_credentials | H:142 `case_retries`, H:149 `case_headers` (HTTP); R:80 |
| 5 routes, plugins, refusals, models | kong.yml.tmpl:12-58; entrypoint.sh:12-53; docker-compose.yml:132-147 | R:80, R:134, R:154, R:223 |
| 6 rate limit 600 in three files | entrypoint.sh:38; docker-compose.yml kong env; .env.example | R:162 |
| 7 compose healthy, key only in kong | tests/compose/check_compose.sh:80-92,105 | check_compose.sh (HTTP, not run) |
| 8 tests/ci pass, trivy scans kong | .github/workflows/ci-security.yml:110-113 | tests/ci/test_ci_workflow.py:214 |
| 9 gate needs all jobs | .github/workflows/ci-kong.yml:56-69 | tests/ci/test_workflow_rules.py:168 |
| 10 no path filter, results, basics | ci-kong.yml:1-20,56-69 | test_workflow_rules.py:192, :211, :331 |
| 11 kong-gate required on master/main | after merge, owner step | unmet until then (by design, D3) |
| 12 gate names are job ids | branch_rules.py:17 | tests/ci/test_branch_rules.py:150 |
| 13 equal next key | entrypoint.sh:36 | R:178 `test_equal_next_key` |
| 14 no Anthropic key | backend/src/config.py:101; backend/src/main.py (client removed) | test_lifespan.py:24, test_settings.py:235, :82, :267, test_model_lifecycle.py:162, test_service_gate.py:396 (all run, pass) |
| 15 CI green, make test-integration | n/a in the diff | unmet so far: no PR checks seen, integration not run here |
| 16 arm64, ready, no query in logs, admin off | kong/Dockerfile:2,11-23; K:68,104-112 | `check_kong.sh config` run (arm64 build ok); H:229, H:246, R:239 (HTTP part not run) |
| 17 body cap | kong.yml.tmpl:53; Dockerfile body size env | R:210 `test_body_size` |
| 18 no buffering, identity, plugins load | kong.yml.tmpl:14,18 and siblings | R:80; H:165, H:149, H:178 (HTTP) |
| 19 cap on five routes, batch passes | Dockerfile body size env | H:192 `case_size_cap`, H:201 `case_batch` (HTTP) |
| 20 embeddings gzip | kong.yml.tmpl:52 | H:209 `case_gzip` (HTTP); R:80 |
| 21 upstream certificate | kong/Dockerfile:19-21 | K:150-178 with H:253 `case_tls` (HTTP); R:239 |

## Test result lines (through worktree.py run E2-T5)

- tests/kong unittest: `Ran 9 tests in 0.227s` / `OK`
- tests/ci unittest: `Ran 71 tests in 3.604s` / `OK`
- poetry run pytest -q, four changed backend files: `119 passed, 2 warnings in 6.17s`
- ruff check: `All checks passed!`; format: `118 files already formatted`; mypy: `Success: no issues found in 33 source files`
- check_kong.sh config: `ok: kong config parse, offline=false`, `ok: kong config parse, offline=true`, `ok: check_kong.sh config`

## Can the tests fail (mutated copies of the tracked files in the scratchpad)

| broken | result |
|---|---|
| key-auth removed from aux | FAIL test_routes_and_plugins (route='aux') |
| compose rate default 601 | FAIL test_rate_limit |
| equal next key rendered twice | FAIL test_equal_next_key (next='demo-kong-llm-key') |
| kong trivy step removed | FAIL test_trivy_scans_kong_image and test_security_jobs_fail_on_a_finding_... |
| kong-integration dropped from gate needs | FAIL test_gate_needs_all_jobs (ci-kong.yml) |
| REPLACE_ME refusal removed | FAIL test_blank_key_exits_non_zero (3 subtests) |
| identity removed from degrade | FAIL test_routes_and_plugins (route='degrade') |
| embeddings retries 1 | FAIL test_routes_and_plugins (route='embeddings') |
| Anthropic key required again | 3 failed, 116 passed (lifespan, db password, model lifecycle) |
| llm_client set again in lifespan | FAIL test_starts_without_anthropic_key |
| kong run lines commented out in ci-kong.yml | still OK (note 1) |

## entrypoint.sh render with odd input

| input | outcome | right? |
|---|---|---|
| either key unset, empty, spaces, `REPLACE_ME` | rc 1, names the variable | right |
| key with pipe or ampersand, newline, trailing space, backslash | rc 1, character message, no value | right |
| key with letters, digits, dot, dash, underscore | renders | right |
| `replace_me` | renders | right per ticket (note 5) |
| NEXT blank; NEXT with a quote; NEXT `REPLACE_ME` | one credential; rc 1; rc 1 | right |
| rate unset or empty | 600 | right |
| rate 0, abc, -1, 1.5, 010, leading or trailing space, two lines | rc 1 | right |
| rate 5 | 5 | right |
| rate of 20 nines | renders and `kong config parse` passes | harmless (loop guard) |
| offline `TRUE`, `True`, `true ` / `true` | 4 routes / 5 routes | right (only exact `true`, fails closed) |
| stub upstream, http or https, host and port | used on chat and embeddings | right |
| upstream with trailing slash, path, query, userinfo, ftp or upper-case scheme, no host after scheme, newline | rc 1 | right |
| upstream with non-numeric port or only a port | renders | wrong, test-only (note 4) |
| EMBED_MODEL with space or pipe; empty | rc 1; default | right |
| KONG_LOG_LEVEL `debug`; `DEBUG` | rc 1; renders, but Kong itself rejects `DEBUG` at start (checked with `kong prepare`) | right |

## Checked and fine

- Callers of the removed client and the now-optional key: `git grep` for `llm_client` and `anthropic_api_key` leaves only config.py and tests. The leftover ANTHROPIC env in ci-backend.yml and check_image.sh is harmless.
- Scope: all 28 files serve the plan; removed tests have a replacement; no skip, xfail or lowered limit (trivy count 2 -> 3, `test_move_has_no_path_skip` narrowed to the three moved files, as planned).
- Docs: README, docs/ci.md, docs/repo-layout.md, .env.example match the code; the docs-only skip sentence matches ci_gate.py.
- Arch and decisions: five routes, header `apikey`, retries 0, 65000 ms timeouts, no buffering, model names, 600 default (D3, D15).

## Not checked

- `check_kong.sh http`, `check_compose.sh`: no compose stack allowed (the infra reviewer holds the slot), so rows marked HTTP are unproven by me.
- `make test-integration` and `gh pr checks` (criterion 15): not run.
- Real OpenAI: UNVERIFIED (stub only, E9).
- Trivy, secret handling, TLS and image hardening: security and infra reviewers.

Left on the machine: docker image `fa-kong-check:local` and temp copies under the session scratchpad.
