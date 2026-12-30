---
key: "E2-T5"
title: "Add Kong model egress routes /llm/* to the compose stack"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T1", "E2-T2", "E2-T3"]
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/12-ai-system.md#1210-config-keys-v31-target", "deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/15-images-and-rollback.md#152-build-and-checks", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079", "deep-dive/16-everything-as-code.md#164-manual-steps"]
issue: {"repo":"Keshav0375/FinAdvisor","number":474,"id":7280046594,"node_id":"I_kwDOSfd6OM8AAAABseyyAg","url":"https://github.com/Keshav0375/FinAdvisor/issues/474"}
branch: "feat/E2-T5-kong-model-egress-service"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/539"
updated: "2026-12-27"
---
## Summary
`docker compose up` runs a Kong that serves five protected `/llm/*` model routes and is the only container that holds the OpenAI key.

## Description
Kong is internal only and serves `/llm/*`; no user request reaches it (ADR-070). Arch 6.5: every route has `key-auth`, `rate-limiting`, `ai-proxy` (E2-T15 adds `langfuse-tracer`); "Kong retries = 0 on `/llm/*`"; "the OpenAI key lives only in Kong"; `kong.yml` is a template in git, the entrypoint renders the optional route and the consumer key from env; "CI runs `kong config parse` on every rendered variant". Read `docs/spikes/S-K1.md` (E2-T1) first and apply its recorded results and fallbacks (for example the embeddings route).

### `kong/` (new), file by file
- `kong/Dockerfile`: `FROM kong:3.9.5@sha256:<digest>`; copies template and entrypoint; `USER kong`; env `KONG_DATABASE=off`, `KONG_PROXY_LISTEN=0.0.0.0:8000`, `KONG_ADMIN_LISTEN=off`, `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m`, `KONG_STATUS_LISTEN=0.0.0.0:8100` (status listener for the health check `/status/ready`; container port, not published), `KONG_PROXY_ACCESS_LOG=off` (the default access log writes query strings); `KONG_PLUGINS=bundled`. The image must also build for `linux/arm64` (E7 runs it on Fargate ARM): pin the multi-arch index digest.
- `kong/kong.yml.tmpl`: one service and one POST route per row below (exact path match). Services: `retries: 0`. Route plugins: `key-auth` (header `apikey`, ASSUMPTION: arch says TBD; `hide_credentials: true`), `rate-limiting` (`minute`, `policy: local`, `limit_by: consumer`; a loop guard only, see below), `ai-proxy` (`max_request_body_size` 1 MB ASSUMPTION, payload logging off). One consumer holding the key, and a second credential for the same consumer when `KONG_LLM_API_KEY_NEXT` is set (key rotation, 08 8.4). No `ip-restriction` plugin and no `/v1/*` route. The provider auth header is an env vault reference, never a literal.
- `kong/entrypoint.sh`: POSIX sh. Renders the template, removes the offline block when its flag is not `true`, adds `upstream_url` from `OPENAI_UPSTREAM_URL` when set (ASSUMPTION: test stub only, never set in AWS, except in the load test (E8-T24)), then starts Kong. `entrypoint.sh render <file>` only writes the config. Exits non-zero with the variable name (never the value) when `OPENAI_API_KEY` or `KONG_LLM_API_KEY` is blank or `REPLACE_ME`, or when a key (also a set `KONG_LLM_API_KEY_NEXT`; unset or blank means no second credential) holds characters outside `[A-Za-z0-9._-]`. When `KONG_LLM_API_KEY_NEXT` equals `KONG_LLM_API_KEY`, render no second credential (`test_render.py`).

Rate limit (arch 6.5): "`rate-limiting` counts requests, not tokens; on `/llm/*` it stays `local`, set high as a loop guard only, and must allow the ingest load." It does not throttle for OpenAI limits or budgets; those stay in `llm_gateway`. It counts in each Kong, so never use a Redis or Valkey policy.

| Route | Model env (default) | `ai-proxy` | Present |
|---|---|---|---|
| `/llm/answer` | `ANSWER_MODEL` (`gpt-6.1-terra`) | `openai`, `llm/v1/chat` | always |
| `/llm/degrade` | `DEGRADE_MODEL` (`gpt-6-luna`) | same | always |
| `/llm/aux` | `AUX_MODEL` (`gpt-6-luna`) | same | always |
| `/llm/offline` | `OFFLINE_MODEL` (`gpt-6.2-sol`) | same | `KONG_OFFLINE_ROUTE_ENABLED=true` |
| `/llm/embeddings` | `EMBED_MODEL` (`text-embedding-3-small`) | `preserve`, `upstream_path: /v1/embeddings` | always |

### Compose and env
- `docker-compose.yml`: service `kong` (`build: ./kong`), port `127.0.0.1:${KONG_LLM_HOST_PORT:-8100}:8000` (local only; the api uses 8000). Users reach the api only; compose sends no user traffic to Kong, healthcheck `kong health`. Its env (not in `x-backend-env`): `OPENAI_API_KEY` and `KONG_LLM_API_KEY` (both `:?` required), `KONG_LLM_API_KEY_NEXT` (optional, passed only when set), `KONG_OFFLINE_ROUTE_ENABLED` (default `false`), `OPENAI_UPSTREAM_URL`, `KONG_LLM_RATE_LIMIT_PER_MINUTE` (default: the value in `docs/spikes/S-L1.md` of E2-T2, or 600 when it says `TBD`, ESTIMATE; a loop guard; the same value in `.env.example`, here and in `kong/entrypoint.sh`), `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`. Set `EMBED_MODEL: text-embedding-3-small` as a literal here: the api's `EMBED_MODEL` still names the old model until E2-T8, which changes this line to read the shared variable. Remove both `ANTHROPIC_*` lines from `x-backend-env`.
- `.env.example`: add every kong env key above with its default (`OPENAI_API_KEY`, `KONG_LLM_API_KEY` as `REPLACE_ME`, `KONG_LLM_API_KEY_NEXT` empty; `KONG_LLM_HOST_PORT=8100`; these names go in `KONG_ONLY_KEYS` below); remove `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`.
- `.env.integration`: remove both `ANTHROPIC_*`; add `OPENAI_API_KEY=demo-openai-api-key`, `KONG_LLM_API_KEY=demo-kong-llm-key`, `KONG_LLM_HOST_PORT=18100` (no value may start with `sk-` or `pa-`).

### Remove the Anthropic requirement so CI stays green (the package and settings stay until E2-T6)
- `backend/src/config.py`: remove the Anthropic boot requirement: `anthropic_api_key: SecretStr | None`, default `None`; keep its blank/placeholder validator.
- `backend/src/main.py`: delete the unused client built in `lifespan`, `app.state.llm_client` and `import anthropic`.
- `backend/tests/test_lifespan.py`: replace both client tests with one that lifespan starts with no `ANTHROPIC_API_KEY`.
- `backend/tests/test_settings.py`: drop `ANTHROPIC_API_KEY` from `REQUIRED_KEYS` and `SECRET_KEYS` (the placeholder test reads `.env.example`); replace `test_missing_anthropic_key_fails_boot` with the same check for `DB_PASSWORD`; in both `.env.example` key tests (`test_voyage_key_loaded` and the `ports` one) add an explicit set `KONG_ONLY_KEYS` and `KONG_LLM_HOST_PORT`.
- `backend/tests/test_model_lifecycle.py`: the missing-env test removes `DB_PASSWORD` instead.
- `backend/tests/test_service_gate.py`: delete the `anthropic_api_key` assert in the `.env.integration` test.
- `tests/compose/check_compose.sh`: line 58 rejects a `kong` image: remove `kong` from the pattern and message, and require `FROM kong:3.9.5@sha256:` in `kong/Dockerfile`; set `KONG_LLM_HOST_PORT` to 38100 and 48100 in the two generated env files; add `kong` to `check_states`; fail if `docker compose config --format json` shows `OPENAI_API_KEY` in any service but `kong`.
- `.github/workflows/ci-compose.yml` (split from `ci.yml` by E2-T3): in the `compose` teardown env replace `ANTHROPIC_API_KEY` with dummy `OPENAI_API_KEY` and `KONG_LLM_API_KEY`.
- `.github/workflows/ci-kong.yml` (new; ADR-079): starts on `pull_request` and `push` to `main` and `master`, with no path filter on the workflow; least-privilege permissions, a concurrency group, a time limit on each job, no secrets, pinned actions. Job `kong-config`: `python -m unittest discover -s tests/kong -p "test_*.py"` (config render tests) then `bash tests/kong/check_kong.sh config`. Job `kong-integration`: `bash tests/kong/check_kong.sh http`. The plugin tests are not in these two jobs: E2-T15 adds them as job `kong-plugin`. Job `changes` runs `.github/scripts/ci_gate.py changed` (same rule as `ci-backend.yml`; ASSUMPTION: wider than the `kong/` of 14.3.1, so a change in `tests/kong/` also runs); `kong-config` and `kong-integration` have `needs: changes` and are skipped when it gives run=false. Last job `kong-gate`: `needs` every other job, `if: always()`, runs `ci_gate.py results`: passes on success or skipped by path, fails on failure or cancelled. Manual step until E7-T4 takes it over (16.4): the owner makes the new gate required by `gh api`: add `kong-gate` to the list in `.github/scripts/branch_rules.py` and, after one green run, run it on `master` and `main`.
- `.github/workflows/ci-security.yml` (E2-T3) job `trivy`: also `docker build` `kong/` and run `trivy image` on it, with the same severity and exit flags as the api image.
- `tests/ci/test_ci_workflow.py` (as E2-T3 leaves it): require `kong-config` and `kong-integration` in `ci-kong.yml`, assert their commands, and assert that the `trivy` job builds `kong` and scans that image.
- `docs/ci.md` (the job) and `docs/repo-layout.md` (`kong/`, `tests/kong/`).

### Tests (new)
- `tests/kong/stub_openai.py`: stub upstream (copy the spike stub as E2-T2 leaves it, with the streamed answer, rerank scores and 1024-number vector).
- `tests/kong/docker-compose.stub.yml`: adds the stub service and sets `OPENAI_UPSTREAM_URL`.
- `tests/kong/test_render.py`: stdlib `unittest` on `entrypoint.sh render`.
- `tests/kong/check_kong.sh [config|http]`: `config` builds the image and runs `kong config parse` with the flag false and true; `http` builds the image, starts `kong` and the stub and checks the HTTP cases; with no argument it does both.

Out of scope: `langfuse-tracer` (E2-T15); inbound `X-FA-*` stripping in the api (E2-T16); the Kong service settings for AWS (E7-T8); gateway code and `KONG_LLM_BASE_URL` (E2-T6). Live run with real OpenAI: E9-T1.

## Tests
- Unit: `tests/kong/test_render.py`, `backend/tests/test_lifespan.py`, `backend/tests/test_settings.py`, `backend/tests/test_model_lifecycle.py`, `backend/tests/test_service_gate.py`
- Integration: `tests/kong/check_kong.sh` (Kong with the stub OpenAI), `tests/compose/check_compose.sh`
- Plan / workflow: `tests/ci/test_ci_workflow.py`, `tests/ci/test_workflow_rules.py`, `tests/ci/test_branch_rules.py`

## Acceptance criteria
- [ ] `bash tests/kong/check_kong.sh`: `/llm/answer` returns 401 without `apikey`, and 200 from the stub with it when the call comes from another container; `/v1/me` on Kong returns 404.
- [ ] Same script: with `KONG_LLM_API_KEY_NEXT` set, both keys get 200; with it unset, the next key gets 401.
- [ ] Same script: with `KONG_OFFLINE_ROUTE_ENABLED=false` `/llm/offline` returns 404, with it `true` the route answers; `kong config parse` passes on both rendered variants.
- [ ] Same script: when the stub answers 500, it has received exactly one request (retries 0); the stub sees the OpenAI auth header and never the `apikey` header.
- [ ] `tests/kong/test_render.py::test_routes_and_plugins` and `::test_blank_key_exits_non_zero`: five routes as in the table, every service `retries: 0`, `key-auth`, `rate-limiting` and `ai-proxy` on each and no `ip-restriction`, no OpenAI key value in the rendered file, and a non-zero exit for a blank key.
- [ ] `tests/kong/test_render.py::test_rate_limit`: each `/llm/*` route has `rate-limiting` with `policy: local` and the default `minute` when `KONG_LLM_RATE_LIMIT_PER_MINUTE` is unset, and the env value when it is set; the default is equal in `.env.example`, `docker-compose.yml` and `kong/entrypoint.sh`, and equals the value in `S-L1.md`, or 600 when that is `TBD`.
- [ ] `tests/compose/check_compose.sh` passes with `kong` healthy and fails if `OPENAI_API_KEY` is added to the api service.
- [ ] `python -m unittest discover -s tests/ci` passes; `tests/ci/test_ci_workflow.py::test_trivy_scans_kong_image` fails if the `trivy` job stops building `kong/` or scanning that image.
- [ ] `tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs`: `kong-gate` needs every job of `ci-kong.yml`.
- [ ] `tests/ci/test_workflow_rules.py::test_no_workflow_path_filter`, `::test_gate_results` and `::test_workflow_basics` pass with `ci-kong.yml`: no workflow path filter; the gate runs always, passes on success or skipped by path, fails on failure, cancelled or an unexpected skipped; permissions, concurrency and time limits are set.
- [ ] After one green run, `kong-gate` is a required check on `master` and `main`, set by the E2-T3 script (command output in the PR).
- [ ] `tests/ci/test_branch_rules.py::test_required_checks_are_job_ids` passes with `kong-gate` in the list.
- [ ] `tests/kong/test_render.py::test_equal_next_key`: with `KONG_LLM_API_KEY_NEXT` equal to `KONG_LLM_API_KEY`, no second credential is rendered.
- [ ] `backend/tests/test_lifespan.py::test_starts_without_anthropic_key`, `backend/tests/test_settings.py::test_missing_db_password_fails_boot`, `::test_env_example_placeholder_rejected_for_every_secret` and `::test_voyage_key_loaded`, `backend/tests/test_model_lifecycle.py::test_missing_env_prints_one_line_with_names_and_exits_1` and `backend/tests/test_service_gate.py::test_demo_env_file_boots_settings_without_real_secrets` pass with no Anthropic key.
- [ ] CI is green, including `kong-config`, `kong-integration`, `kong-gate`, `backend-static`, `backend-unit`, `backend-integration`, `compose`, `trivy`; `make test-integration` passes.
- [ ] `bash tests/kong/check_kong.sh`: `docker buildx build --platform linux/arm64 kong/` exits 0; in the running container `http://127.0.0.1:8100/status/ready` answers 200, also from another container at `kong:8100`; after a request with `?probe=secret123`, `docker compose logs kong` does not contain `secret123`.
- [ ] `tests/kong/test_render.py::test_body_size`: each `ai-proxy` has `max_request_body_size` of 1,048,576 bytes and `kong/Dockerfile` sets `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m`.
