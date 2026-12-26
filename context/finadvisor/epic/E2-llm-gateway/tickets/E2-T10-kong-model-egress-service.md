---
key: "E2-T10"
title: "Add Kong model egress routes /llm/* to the compose stack"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T9"]
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/12-ai-system.md#1210-config-keys-v31-target", "deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":474,"id":7280046594,"node_id":"I_kwDOSfd6OM8AAAABseyyAg","url":"https://github.com/Keshav0375/FinAdvisor/issues/474"}
branch: null
pr: null
updated: "2026-12-26"
---
## Summary
`docker compose up` runs a Kong that serves five protected `/llm/*` model routes and is the only container that holds the OpenAI key.

## Description
Arch 6.5: every route has `key-auth`, `ip-restriction`, `rate-limiting`, `ai-proxy`; "Kong retries = 0 on `/llm/*`"; "the OpenAI key lives only in Kong"; `kong.yml` is a template in git, the entrypoint renders the optional route and the consumer key from env; "CI runs `kong config parse` on every rendered variant". Read `docs/spikes/S-K1.md` (E2-T9) first and apply its recorded results and fallbacks (for example the embeddings route).

### `kong/` (new), file by file
- `kong/Dockerfile`: `FROM kong:3.9.5@sha256:<digest>`; copies template and entrypoint; `USER kong`; env `KONG_DATABASE=off`, `KONG_PROXY_LISTEN=0.0.0.0:8000`, `KONG_ADMIN_LISTEN=off`, `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m`, `KONG_STATUS_LISTEN=127.0.0.1:8100` (status listener on localhost, 08; container port, not published), `KONG_PROXY_ACCESS_LOG=off` (the default access log writes query strings); `KONG_PLUGINS=bundled`. The image must also build for `linux/arm64` (E7 runs it on Fargate ARM): pin the multi-arch index digest.
- `kong/kong.yml.tmpl`: one service and one POST route per row below (exact path match). Services: `retries: 0`. Route plugins: `key-auth` (header `apikey`, ASSUMPTION: arch says TBD; `hide_credentials: true`), `ip-restriction` (allow list), `rate-limiting` (`minute`, `policy: local`, `limit_by: consumer`; a loop guard only, see below), `ai-proxy` (`max_request_body_size` 1 MB ASSUMPTION, payload logging off). One consumer holding the key. The provider auth header is an env vault reference, never a literal.
- `kong/entrypoint.sh`: POSIX sh. Renders the template, removes the offline block when its flag is not `true`, adds `upstream_url` from `OPENAI_UPSTREAM_URL` when set (ASSUMPTION: test stub only, never set in AWS), then starts Kong. `entrypoint.sh render <file>` only writes the config. Exits non-zero with the variable name (never the value) when `OPENAI_API_KEY` or `KONG_LLM_API_KEY` is blank or `REPLACE_ME`, or when a key holds characters outside `[A-Za-z0-9._-]`.

Rate limit (arch 6.5): "`rate-limiting` counts requests, not tokens; on `/llm/*` it stays `local`, set high as a loop guard only, and must allow the ingest load." It does not throttle for OpenAI limits or budgets; those stay in `llm_gateway`. It counts in each Kong, so never use a Redis or Valkey policy.

| Route | Model env (default) | `ai-proxy` | Present |
|---|---|---|---|
| `/llm/answer` | `ANSWER_MODEL` (`gpt-6.1-terra`) | `openai`, `llm/v1/chat` | always |
| `/llm/degrade` | `DEGRADE_MODEL` (`gpt-6-luna`) | same | always |
| `/llm/aux` | `AUX_MODEL` (`gpt-6-luna`) | same | always |
| `/llm/offline` | `OFFLINE_MODEL` (`gpt-6.2-sol`) | same | `KONG_OFFLINE_ROUTE_ENABLED=true` |
| `/llm/embeddings` | `EMBED_MODEL` (`text-embedding-3-small`) | `preserve`, `upstream_path: /v1/embeddings` | always |

### Compose and env
- `docker-compose.yml`: service `kong` (`build: ./kong`), port `127.0.0.1:${KONG_LLM_HOST_PORT:-8100}:8000` (the api uses 8000), healthcheck `kong health`. Its env (not in `x-backend-env`): `OPENAI_API_KEY` and `KONG_LLM_API_KEY` (both `:?` required), `KONG_OFFLINE_ROUTE_ENABLED` (default `false`), `OPENAI_UPSTREAM_URL`, `KONG_LLM_ALLOW_CIDRS` (ASSUMPTION; compose default `127.0.0.1/32,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16`, entrypoint default `127.0.0.1/32`), `KONG_LLM_RATE_LIMIT_PER_MINUTE` (default 600, ESTIMATE; a loop guard; E2-T1 may raise it, never lower it), `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`. Set `EMBED_MODEL: text-embedding-3-small` as a literal here: the api's `EMBED_MODEL` still names the old model until E2-T11, which changes this line to read the shared variable. Remove both `ANTHROPIC_*` lines from `x-backend-env`.
- `.env.example`: add every kong env key above with its default (`OPENAI_API_KEY`, `KONG_LLM_API_KEY` as `REPLACE_ME`; `KONG_LLM_HOST_PORT=8100`; these names go in `KONG_ONLY_KEYS` below); remove `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`.
- `.env.integration`: remove both `ANTHROPIC_*`; add `OPENAI_API_KEY=demo-openai-api-key`, `KONG_LLM_API_KEY=demo-kong-llm-key`, `KONG_LLM_HOST_PORT=18100` (no value may start with `sk-` or `pa-`).

### Remove the Anthropic requirement so CI stays green (the package and settings stay until E2-T2)
- `backend/src/config.py`: remove the Anthropic boot requirement: `anthropic_api_key: SecretStr | None`, default `None`; keep its blank/placeholder validator.
- `backend/src/main.py`: delete the unused client built in `lifespan`, `app.state.llm_client` and `import anthropic`.
- `backend/tests/test_lifespan.py`: replace both client tests with one that lifespan starts with no `ANTHROPIC_API_KEY`.
- `backend/tests/test_settings.py`: drop `ANTHROPIC_API_KEY` from `REQUIRED_KEYS` and `SECRET_KEYS` (the placeholder test reads `.env.example`); replace `test_missing_anthropic_key_fails_boot` with the same check for `DB_PASSWORD`; in both `.env.example` key tests (`test_voyage_key_loaded` and the `ports` one) add an explicit set `KONG_ONLY_KEYS` and `KONG_LLM_HOST_PORT`.
- `backend/tests/test_model_lifecycle.py`: the missing-env test removes `DB_PASSWORD` instead.
- `backend/tests/test_service_gate.py`: delete the `anthropic_api_key` assert in the `.env.integration` test.
- `tests/compose/check_compose.sh`: line 58 rejects a `kong` image: remove `kong` from the pattern and message, and require `FROM kong:3.9.5@sha256:` in `kong/Dockerfile`; set `KONG_LLM_HOST_PORT` to 38100 and 48100 in the two generated env files; add `kong` to `check_states`; fail if `docker compose config --format json` shows `OPENAI_API_KEY` in any service but `kong`.
- `.github/workflows/ci.yml`: in the `compose` teardown env replace `ANTHROPIC_API_KEY` with dummy `OPENAI_API_KEY` and `KONG_LLM_API_KEY`. Add job `kong-config` (timeout set, no secrets, pinned actions): `python -m unittest discover -s tests/kong -p "test_*.py"` then `bash tests/kong/check_kong.sh`.
- `tests/ci/test_ci_workflow.py`: add `kong-config` to `JOBS` and assert its two commands.
- `docs/ci.md` (the job) and `docs/repo-layout.md` (`kong/`, `tests/kong/`).

### Tests (new)
- `tests/kong/stub_openai.py`: stub upstream (copy and trim the E2-T9 stub).
- `tests/kong/docker-compose.stub.yml`: adds the stub service and sets `OPENAI_UPSTREAM_URL`.
- `tests/kong/test_render.py`: stdlib `unittest` on `entrypoint.sh render`.
- `tests/kong/check_kong.sh`: builds the image, runs `kong config parse` with the flag false and true, then starts `kong` and the stub and checks the HTTP cases.

Out of scope: `langfuse-tracer` (E2-T8); edge routes `/v1/*`, health routes and `X-FA-*` stripping (E7-T15); gateway code and `KONG_LLM_BASE_URL` (E2-T2).

## Acceptance criteria
- [ ] `bash tests/kong/check_kong.sh`: `/llm/answer` returns 401 without `apikey`, 200 from the stub with it, and 403 with the key when `KONG_LLM_ALLOW_CIDRS=127.0.0.1/32` is set and the call comes from another container, also with `X-Forwarded-For: 127.0.0.1`.
- [ ] Same script: with `KONG_OFFLINE_ROUTE_ENABLED=false` `/llm/offline` returns 404, with it `true` the route answers; `kong config parse` passes on both rendered variants.
- [ ] Same script: when the stub answers 500, it has received exactly one request (retries 0); the stub sees the OpenAI auth header and never the `apikey` header.
- [ ] `python -m unittest tests/kong/test_render.py`: five routes as in the table, every service `retries: 0`, the four plugins on each, no OpenAI key value in the rendered file, and a non-zero exit for a blank key.
- [ ] `python -m unittest tests/kong/test_render.py`: each `/llm/*` route has `rate-limiting` with `policy: local` and `minute: 600` when `KONG_LLM_RATE_LIMIT_PER_MINUTE` is unset, and the env value when it is set.
- [ ] `tests/compose/check_compose.sh` passes with `kong` healthy and fails if `OPENAI_API_KEY` is added to the api service.
- [ ] CI is green, including `kong-config`, `backend-static`, `backend-unit`, `backend-integration`, `compose`, `trivy`; `make test-integration` passes.
- [ ] `bash tests/kong/check_kong.sh`: `docker buildx build --platform linux/arm64 kong/` exits 0; in the running container `http://127.0.0.1:8100/status` answers 200; after a request with `?probe=secret123`, `docker compose logs kong` does not contain `secret123`.
