# E2 tickets T12 to T17 against origin/master
Read-only. Base: `git show origin/master:<path>` and `git grep -n <pat> origin/master -- <path>`. Local checkout not touched. Line numbers are origin/master's. Nothing judged; facts only.

## Q1. T13 (budget guard, ledger export)
answer: `tenants` has no `monthly_budget_usd`; `llm_ledger` has no `tenant_id`, `turn_id` or `month`; the grants on `llm_ledger` are fa_app SELECT, INSERT and fa_eval SELECT only (no fa_worker, no fa_eval INSERT). `LLM_MONTHLY_HARD_STOP_USD` and `PREFLIGHT_LEDGER_MAX_USD` appear nowhere. `PERSIST_BUCKET` exists in config and env files. `boto3` and `moto` are pinned in pyproject but not referenced in config.py. `rls.py` and the RLS test lists have no budget tables.
evidence:
- `backend/src/config.py:157` `persist_bucket: str | None = _env("PERSIST_BUCKET", default=None)`
- `.env.example:106` `PERSIST_BUCKET=REPLACE_ME`; `docker-compose.yml:40` `PERSIST_BUCKET:`
- `backend/pyproject.toml:26` `boto3 = "1.45.8"`; `backend/pyproject.toml:38` `moto = {version = "5.2.7", extras = ["s3"]}`
- `git grep -n LLM_MONTHLY_HARD_STOP_USD origin/master` : no output (exit 1)
- `git grep -n PREFLIGHT_LEDGER_MAX_USD origin/master` : no output (exit 1)
- `git grep -n -E 'boto3|moto' origin/master -- backend/src/config.py` : no output
- tenants: `backend/migrations/versions/0002_v3_schema.py:40-49` "CREATE TABLE tenants (id, slug, kind, home_cell, corpus_epoch, acl_version, active_embed_gen, llm_egress_ack)"
- llm_ledger: `0002_v3_schema.py:250-258` "CREATE TABLE llm_ledger (id, ts, provider, model, tokens_in, tokens_out, cost_usd, request_id)"
- grants: `backend/migrations/versions/0003_roles_rls.py:81` "GRANT SELECT, INSERT ON llm_ledger TO fa_app"; `:82-83` "GRANT SELECT ON ... langfuse_usage, llm_ledger TO fa_eval"; no fa_worker grant on llm_ledger in `_GRANTS` (`:27-45`)
- policies: `0003_roles_rls.py:239` `_policy("llm_ledger", "read", "SELECT", "fa_app, fa_eval", "true")`; `:240` `_policy("llm_ledger", "insert", "INSERT", "fa_app", check="true")`
- RLS list: `backend/src/db/rls.py:50` `"llm_ledger": ("read", "insert"),`; `rls.py:33` `"tenants": ("select", "update_worker", "eval_pin"),`; table map `rls.py:18-39`
- RLS tests: `backend/tests/integration/test_rls_roles.py:63-68` lists llm_ledger for fa_app SELECT/INSERT and fa_eval SELECT only; `backend/tests/integration/test_v3_schema.py:221` `GLOBAL_TABLES = {"tenants", "embedding_generations", "llm_ledger", "langfuse_usage"}`
- `backend/src/llm_gateway/budget.py`, `ledger_export.py`, migration 0006: absent (see Files)

## Q2. T14 (API request limits)
answer: `backend/src/errors.py` exists, with `FinAdvisorError` and the auth errors but no rate-limit error. The 401/503/421 body is built in `main.py` `auth_exception_handler` with fields code, message, request_id, retryable; no `RATE_LIMITED` anywhere. Settings `RATE_LIMIT_*` are absent. `POST /v1/chat` does not exist.
evidence:
- `backend/src/errors.py:4-23` classes: FinAdvisorError, AuthorizationError, AuthenticationError, AuthUnavailableError, WrongCellError, DirectoryInvalid
- `backend/src/main.py:37-41` `_AUTH_ERRORS` ... `AuthenticationError: (401, "UNAUTHENTICATED", "Authentication is required.", False)`
- `backend/src/main.py:124-134` `auth_exception_handler` builds `{"error": {"code", "message", "request_id", "retryable"}}`, `WWW-Authenticate: Bearer` on 401
- `git grep -n "RATE_LIMIT" origin/master -- backend .env.example docker-compose.yml`: no output
- `git ls-tree -r --name-only origin/master backend/src/api`: only `api/__init__.py`, `api/probes.py`

## Q3. T15 (Langfuse generation spans, tracer plugin)
answer: `user_hash(user_id: str) -> str` exists and returns the first 16 hex chars of sha256. `test_turn_completes_without_a_tracer` exists and calls `root.child("llm_0", as_type="generation")`. `LANGFUSE_ENABLED` and `LANGFUSE_HOST` are in config.py and `.env.example`. `_url_safe` exists but its decorator covers only anthropic_base_url, voyage_base_url, cognito_jwks_url, so `langfuse_host` is not checked by it. The `http://langfuse.test.invalid` line is in test_settings.py. `as_type="generation"` appears in no backend/src file; `as_type` appears only as a parameter with default "span".
evidence:
- `backend/src/observability/tracing.py:213-215` `def user_hash(user_id: str) -> str:` "Stable short hash of a user id ..." `return hashlib.sha256(user_id.encode()).hexdigest()[:16]`
- `backend/tests/test_tracing.py:397-402` `def test_turn_completes_without_a_tracer() -> None:` ... `with root.child("llm_0", as_type="generation") as child:`
- `backend/src/config.py:162` `langfuse_enabled: bool = _env("LANGFUSE_ENABLED", default=False)`; `config.py:163` `langfuse_host: str | None = _env("LANGFUSE_HOST", default=None)`
- `.env.example:111` `LANGFUSE_ENABLED=false`; `.env.example:112` `LANGFUSE_HOST=REPLACE_ME`
- `backend/src/config.py:234-236` `@field_validator("anthropic_base_url", "voyage_base_url", "cognito_jwks_url", mode="after")` then `def _url_safe(cls, value: str | None)`
- `backend/src/config.py:261-270` (cross-field check) requires LANGFUSE_HOST, PUBLIC_KEY, SECRET_KEY when enabled; no scheme check on host
- `backend/tests/test_settings.py:110` `monkeypatch.setenv("LANGFUSE_HOST", "http://langfuse.test.invalid")`
- `git grep -n 'as_type' origin/master -- backend/src`: only `backend/src/observability/tracing.py:167,174,201,205,231,240,273,285` (parameter, default "span"; no literal "generation")
- `git grep -nE 'as_type=.generation' origin/master -- backend/src`: no output (exit 1)
- Kong plugin and `kong/` directory: absent (`kong/Dockerfile`, `kong/kong.yml.tmpl`, `kong/entrypoint.sh`, `tests/kong/*`, `.github/workflows/ci-kong.yml`)

## Q4. T16 (api edge middleware)
answer: `request_logging_middleware` is defined at `main.py:169` and registered at `main.py:110` via `app.middleware("http")`. `RequestContextMiddleware` is defined at `observability/logging.py:40` (BaseHTTPMiddleware) and registered at `main.py:109` (`app.add_middleware`) and imported at `main.py:27`. `bind_request_context` is at `logging.py:35`. `run_api` is at `entrypoint.py:69-71` and calls `uvicorn.run("src.main:app", host=API_HOST, port=settings.port, workers=1)` with no `timeout_keep_alive`. The two middleware tests are `test_logging.py:131` and `:139`; `test_contextvars_binding` is at `test_logging.py:40`. Starlette in poetry.lock is 1.11.2.
evidence:
- `backend/src/main.py:109-110` "app.add_middleware(RequestContextMiddleware)" / "app.middleware(\"http\")(request_logging_middleware)"
- `backend/src/main.py:169` `async def request_logging_middleware(`
- `backend/src/observability/logging.py:35-37` `def bind_request_context(*, request_id: str) -> None:`; `logging.py:40` `class RequestContextMiddleware(BaseHTTPMiddleware):`
- `backend/src/entrypoint.py:69-70` `def run_api(settings: Settings) -> int:` / `uvicorn.run("src.main:app", host=API_HOST, port=settings.port, workers=1)`
- `backend/tests/test_logging.py:40` `def test_contextvars_binding(`; `:131` `async def test_request_context_middleware_sets_request_id()`; `:139` `async def test_request_context_middleware_generates_request_id()`
- `backend/tests/test_entrypoint.py:41-45` pins `{"host": "0.0.0.0", "port": 8000, "workers": 1}` exactly
- starlette: `backend/poetry.lock` line 2917-2918 `name = "starlette"` / `version = "1.11.2"`
- `backend/pyproject.toml:9` `fastapi = ">=0.115.0"`
- `api_workers` / `API_WORKERS`, `REQUEST_MAX_BYTES`, `RATE_LIMIT_FUSE_*`: `git grep` in config.py and .env.example: no output
- `api/edge.py`: absent

## Q5. T17 (conversation and feedback routes)
answer: `backend/src/api` has only `probes.py`; there is no `/v1/me`, no conversations or messages route, no DELETE and no feedback route. Columns: conversations has `title` and `updated_at` but no `deleted_at`; messages has no `created_at`, no `steps`; users has no `display_name`; feedback has `user_id`, `message_id`, `score`, `comment` and no UNIQUE beyond the PK `(tenant_id, id)`. fa_app has no DELETE grant on conversations (only fa_worker has DELETE, on other tables).
evidence:
- `git ls-tree -r --name-only origin/master backend/src/api`: `backend/src/api/__init__.py`, `backend/src/api/probes.py`
- conversations: `0002_v3_schema.py:148-154` "CREATE TABLE conversations (tenant_id, id, user_id, title text, created_at, updated_at, PRIMARY KEY (tenant_id, id), FOREIGN KEY (tenant_id, user_id) REFERENCES users)"
- messages: `0002_v3_schema.py:158-175` columns tenant_id, id, conversation_id, turn_id, role, content, status (CHECK complete/refused/interrupted/failed), model, prompt_version, citations jsonb, retrieval_chunk_ids, retrieval_degraded, usage jsonb, refusal_code; no created_at, no steps
- users: `0002_v3_schema.py:50-58` tenant_id, id, idp_sub, role, tier, jurisdictions; UNIQUE (tenant_id, idp_sub); no display_name
- feedback: `0002_v3_schema.py:275-285` "CREATE TABLE feedback (tenant_id, id, message_id, user_id, score smallint CHECK (score IN (-1, 1)), comment text, PRIMARY KEY (tenant_id, id), FOREIGN KEY ...)"; no UNIQUE on (tenant_id, user_id, message_id)
- constraints/policies: `0003_roles_rls.py:208` `("conversations", _OWN_SUBJECT, ...)`, `:209` messages, `:212-215` feedback (policy "app" ALL for fa_app, `_policy(table, "app", "ALL", "fa_app", own, check)` at `:21`)
- fa_app grants: `0003_roles_rls.py:30-32` "GRANT SELECT, INSERT, UPDATE ON conversations, messages, turn_events, feedback, ... TO fa_app" and "GRANT SELECT, INSERT ON llm_ledger TO fa_app"; no DELETE for fa_app anywhere (`git grep -n DELETE origin/master -- backend/migrations/versions` lists only fa_worker grants at `0003:84` and `:87`)
- `backend/src/main.py` has no `/v1/me` route; `backend/src/api/probes.py` holds `/healthz` and `/readyz` only

## Q6. Validation exception handler (RequestValidationError)
answer: None. `main.py` registers handlers only for FinAdvisorError, the three auth errors, and Exception. Nothing imports RequestValidationError.
evidence: `backend/src/main.py:112-115` `app.add_exception_handler(FinAdvisorError, ...)`, `for auth_error in _AUTH_ERRORS: ...`, `app.add_exception_handler(Exception, unhandled_exception_handler)`; `git grep -n RequestValidationError origin/master -- backend/src`: no output.

## Q7. Tests that pin routes, middleware or settings these tickets change
answer: These existing tests pin what T14 to T16 change:
- `backend/tests/test_entrypoint.py:41-45` pins uvicorn kwargs `{"host","port","workers": 1}` exactly (T16 changes to `timeout_keep_alive=305` and `workers=API_WORKERS`).
- `backend/tests/test_logging.py:131-146` two `request_context_middleware` tests (T16 removes them). `test_logging.py:40` `test_contextvars_binding` must keep working.
- `backend/tests/test_settings.py:97-110` `TestLangfuse` (T15 changes host to https at `:110`; the `:97` enabled-without-keys test asserts the key names).
- `backend/tests/test_settings.py:260` `{"VOYAGE_API_KEY", "EMBED_MODEL", "EMBED_DIM", "PERSIST_BUCKET"} <= set(keys)` (kong/compose key set; T13 and T15 touch shared env files).
- `backend/tests/test_tracing.py:397` `test_turn_completes_without_a_tracer` (T15 says it must still pass).
- `backend/tests/integration/test_rls_roles.py:63-68` and `backend/tests/integration/rls_support.py:149` table and grant lists (T13 adds two tables and grants).
- `backend/tests/integration/test_v3_schema.py:221` GLOBAL_TABLES (T13 adds tenant_budget and budget_reservation, both tenant tables).
- `backend/tests/test_service_gate.py` pins integration test counts per file (T12, T13, T14, T17 each add to ADDED_INTEGRATION; file exists).
- `backend/tests/test_migrations.py` exists (T17 names it).
- `backend/tests/integration/rls_support.py` exists.
Not checked: whether `backend/tests/test_service_gate.py` currently lists ADDED_INTEGRATION entries; `docker-compose.yml` `x-backend-env` shape.

## Not found
Searched: `git ls-tree -r --name-only origin/master backend/src`, `... backend/src/api`, `... backend/migrations/versions`, `... backend/tests`, `... kong tests/kong`, plus the `git grep` lines above. Migrations on master: 0001_baseline, 0002_v3_schema, 0003_roles_rls, 0004_user_lookup_policy, 0005_worker_reads_generations. The next free migration number is 0006 (assumed by T13 and T17).

Assumed by T12 to T17 and absent on origin/master. None of these is made by T12 to T17 themselves, so they come from E2-T5 to E2-T11 (or are named as their dependencies):
- `backend/src/llm_gateway/` (all files: gateway.py, transport.py, budget.py, breaker.py, shed.py, ledger_export.py) — E2-T6, T7, T11 (budget.py), T12, T13
- `backend/src/chat_pipeline/pipeline.py`, `backend/src/api/chat.py`, `POST /v1/chat`, the `Busy` mapping — E2-T11
- `Ledger.append`, `KongTransport`, `GatewayRequest`, llm_ledger tenant_id/turn_id/month columns — E2-T7 (T13 requires them)
- Valkey client on `app.state.valkey` and any `valkey` setting in config.py — E2-T10 (T14 requires it; `git grep -n -i valkey origin/master -- backend/src/config.py` returned nothing)
- `kong/` tree, `tests/kong/`, `.github/workflows/ci-kong.yml`, `docs/spikes/S-K1.md` — E2-T1, T2, T5 (T12 and T15 require them)
- `tests/ci/test_workflow_rules.py` — absent; T15 adds an assertion to it
- `backend/tests/llm_gateway/`, `backend/tests/chat_pipeline/`, `backend/tests/integration/test_budget.py`, `test_ledger_export.py`, `test_conversations.py`, `test_rate_limit.py` — created by the tickets named in each (T12, T13, T14, T15, T17)
- `app.state.redactor` exists (`main.py:70`), so T17's redactor use has a base; the pipeline that stores `messages` rows does not.

## Files changed per ticket
Exists = on origin/master today. "new" = to be created by that ticket. "change" = existing file the ticket edits.

T12 (breaker, degrade, concurrency, shed):
- backend/src/llm_gateway/breaker.py — new, absent
- backend/src/llm_gateway/shed.py — new, absent
- backend/src/llm_gateway/gateway.py — change, absent (E2-T6)
- backend/src/llm_gateway/transport.py — change, absent (E2-T7)
- backend/src/llm_gateway/budget.py — change (top_up call), absent (E2-T11)
- backend/src/chat_pipeline/pipeline.py — change, absent (E2-T11)
- backend/src/api/chat.py — change (BUSY mapping), absent (E2-T11)
- backend/src/config.py — change, exists
- .env.example — change, exists
- docker-compose.yml — change, exists
- backend/tests/llm_gateway/test_breaker.py, test_degrade.py, test_concurrency.py, test_shed.py — new, absent
- backend/tests/chat_pipeline/test_busy.py — new, absent
- backend/tests/integration/test_degrade_stub_kong.py — new, absent
- backend/tests/test_service_gate.py — change, exists
- docs/spikes/S-K1.md — read, absent (E2-T1)

T13 (budget, ledger export):
- backend/migrations/versions/0006_* — new, absent (next free number; 0001 to 0005 exist)
- backend/src/llm_gateway/budget.py — change (replace always-allow), absent (E2-T11)
- backend/src/llm_gateway/ledger_export.py — new, absent
- backend/src/db/rls.py — change, exists
- backend/tests/integration/rls_support.py — change, exists
- backend/tests/integration/test_rls_roles.py — change, exists
- backend/tests/integration/test_v3_schema.py — change, exists
- backend/tests/integration/test_budget.py — new, absent
- backend/tests/integration/test_ledger_export.py — new, absent
- backend/tests/test_service_gate.py — change, exists
- backend/src/config.py — change (PREFLIGHT_LEDGER_MAX_USD), exists (field absent)
- .env.example, docker-compose.yml — change, exist
- docs/testing.md — change, exists

T14 (request limits):
- backend/src/api/rate_limit.py — new, absent
- backend/src/errors.py — change (429 error), exists
- backend/src/main.py — change (handler), exists
- backend/src/config.py — change, exists
- .env.example, docker-compose.yml — change, exist
- backend/tests/unit/test_rate_limit.py — new, absent
- backend/tests/integration/test_rate_limit.py — new, absent
- backend/tests/test_settings.py — change, exists
- backend/src/api/chat.py — change (dependency), absent (E2-T11)

T15 (Langfuse tracer plugin):
- kong/plugins/langfuse-tracer/handler.lua — new, absent
- kong/plugins/langfuse-tracer/schema.lua — new, absent
- kong/Dockerfile — change, absent (E2-T5)
- kong/kong.yml.tmpl — change, absent (E2-T5)
- kong/entrypoint.sh — change, absent (E2-T5)
- tests/kong/stub_langfuse.py — new, absent
- tests/kong/check_langfuse_tracer.sh — new, absent
- tests/kong/stub_openai.py — change, absent (E2-T5)
- tests/kong/test_render.py — change, absent (E2-T5)
- .github/workflows/ci-kong.yml — change, absent (E2-T3/T5)
- tests/ci/test_workflow_rules.py — change, absent
- backend/src/llm_gateway/transport.py, gateway.py — change headers, absent (E2-T6/T7)
- backend/src/config.py — change (_url_safe for LANGFUSE_HOST), exists
- backend/tests/test_settings.py — change, exists
- backend/tests/test_tracing.py — read, exists
- backend/src/observability/tracing.py — read (user_hash), exists
- backend/tests/llm_gateway/test_trace_headers.py — new, absent
- .env.example — change, exists
- tests/compose/check_compose.sh — read, exists (verified)

T16 (edge middleware):
- backend/src/api/edge.py — new, absent
- backend/src/main.py — change (remove request_logging_middleware and RequestContextMiddleware; add edge), exists
- backend/src/observability/logging.py — change (remove RequestContextMiddleware), exists
- backend/src/entrypoint.py — change (run_api), exists
- backend/src/config.py — change, exists
- .env.example, docker-compose.yml — change, exist
- backend/tests/test_logging.py — change, exists
- backend/tests/test_entrypoint.py — change, exists
- backend/tests/test_settings.py — change, exists
- backend/tests/unit/test_edge.py — new, absent

T17 (conversation and feedback routes):
- backend/src/api/me.py — new, absent
- backend/src/api/conversations.py — new, absent
- backend/src/main.py — change (include routers), exists
- backend/migrations/versions/0006_* (or next) — new, absent
- backend/src/chat_pipeline/pipeline.py — change, absent (E2-T11)
- backend/tests/test_service_gate.py — change, exists
- backend/tests/unit/test_conversation_schemas.py — new, absent
- backend/tests/integration/test_conversations.py — new, absent
- backend/tests/test_migrations.py — read, exists
- backend/src/api/probes.py — read (pattern), exists
- backend/src/auth/principal.py — read (get_principal), exists
