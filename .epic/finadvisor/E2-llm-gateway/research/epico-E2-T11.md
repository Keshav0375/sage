# E2-T11 answer workflow, SSE mapper: state on origin/master
Base: `git show origin/master:<path>` (the local checkout was not read). Line numbers are of origin/master.

## (1) backend/src on origin/master; chat_pipeline, api/chat.py, docs/contracts
answer: backend/src has api/ (probes.py only), auth/, cache/, cells/, db/, observability/, pii/, retrieval/, config.py, errors.py, ids.py, main.py, entrypoint.py, model_lifecycle.py. No chat_pipeline, no llm_gateway, no api/chat.py, no docs/contracts (docs/ holds ci.md, repo-layout.md, testing.md, spikes/).
evidence: `git ls-tree -r --name-only origin/master backend/src` lists `backend/src/api/probes.py`, `backend/src/errors.py`, `backend/src/main.py` and no chat/llm_gateway file; `git ls-tree -r --name-only origin/master docs` -> "docs/ci.md, docs/repo-layout.md, docs/spikes/S-C2.md, docs/spikes/S-V1.md, docs/testing.md"

## (2) Tables, constraints, policies, grants (migrations 0001-0005)
Migrations present: 0001_baseline, 0002_v3_schema, 0003_roles_rls, 0004_user_lookup_policy, 0005_worker_reads_generations.

tenants (0002:40-49): `id uuid PK`, `slug text NOT NULL UNIQUE`, `kind text NOT NULL CHECK (firm|public|eval)`, `home_cell text NOT NULL DEFAULT 'use1-a'`, `corpus_epoch bigint NOT NULL DEFAULT 0`, `acl_version bigint NOT NULL DEFAULT 0`, `active_embed_gen smallint NOT NULL DEFAULT 1 REFERENCES embedding_generations(gen)`, `llm_egress_ack boolean NOT NULL DEFAULT false`.
- grants (0003:76-93): `GRANT SELECT ON ... tenants ... TO fa_app, fa_eval` (line 77-78, "chunks, documents, document_versions, tenants, users, embedding_generations"); `GRANT SELECT (id, corpus_epoch, active_embed_gen), UPDATE (corpus_epoch, active_embed_gen) ON tenants TO fa_worker` (line 91-92).
- policies: `tenants_select` (id = app tenant OR public), `tenants_update_worker` (UPDATE, fa_worker, id = app tenant), `tenants_eval_pin` (0003 `_policies()`).

users (0002:50-59): PK (tenant_id,id), `idp_sub text NOT NULL`, `role` CHECK, `tier` CHECK, `jurisdictions text[] NOT NULL`. Policies: `users_select_app`, `users_update_admin`, `users_lookup` (0004:22-24).

documents (0002:60-74): `tenant_id uuid NOT NULL`, `id uuid NOT NULL`, `doc_key text NOT NULL`, `source_id text NOT NULL`, `title text NOT NULL` (line 65), `doc_type text NOT NULL`, `jurisdiction text NOT NULL`, `tier_required smallint NOT NULL CHECK 1..3`, `licence_class text NOT NULL` (line 69), `source_class text NOT NULL`, `status text NOT NULL`; PK (tenant_id,id); UNIQUE (tenant_id, doc_key).
- grants: `GRANT SELECT ON documents TO fa_app, fa_eval`; `GRANT SELECT, INSERT, UPDATE, DELETE ON chunks, documents, document_versions TO fa_worker` (0003:84).
- policies: `documents_select_app` FOR SELECT fa_app, fa_eval USING acl_read (`tenant own-or-public AND tier/jurisdiction ACL`, 0003 `_policies()`); `documents_worker` ALL fa_worker own tenant; `documents_eval_pin`.

document_versions (0002:75-96): `tenant_id`, `version_id uuid`, `doc_id uuid`, `version_key text`, `valid_range daterange NOT NULL`, `system_range tstzrange NOT NULL`, `bronze_sha256 text NOT NULL`, `parser_version text NOT NULL`, `scan_passed boolean NOT NULL DEFAULT false`, `status text NOT NULL CHECK (ingesting|active|superseded|quarantined|erased)`; PK (tenant_id, version_id); FK (tenant_id, doc_id) -> documents. Policy `document_versions_select_app` uses an EXISTS on documents (0003 `version_read`).

chunks (0002:97-146): `tenant_id`, `id`, `document_id`, `version_first_id`, `version_last_id`, `parent_id`, `kind CHECK (child|parent)`, `chunk_index integer NOT NULL`, `section_path text NOT NULL`, `content text NOT NULL`, `chunk_hash text NOT NULL`, `valid_range daterange NOT NULL`, `system_range tstzrange NOT NULL`, `embed_gen smallint NOT NULL REFERENCES embedding_generations(gen)`, `embedding halfvec(1024)` (nullable), `tsv tsvector GENERATED`, `tier_required smallint NOT NULL`, `jurisdiction text NOT NULL`. No `title` column (title is on documents). Constraints: `chunks_embedding_child_only`, `chunks_no_overlap` (EXCLUDE), `chunks_identity` UNIQUE index.
- grants: `GRANT SELECT ON chunks TO fa_app, fa_eval` (0003:77); fa_worker ALL (0003:84).
- policy `chunks_select_app` USING acl_read; `chunks_worker` ALL own tenant.

conversations (0002:148-156): `tenant_id`, `id uuid`, `user_id uuid NOT NULL`, `title text`, `created_at timestamptz NOT NULL DEFAULT now()`, `updated_at timestamptz NOT NULL DEFAULT now()`; PK (tenant_id,id); FK (tenant_id,user_id) -> users.
- grants: `GRANT SELECT, INSERT, UPDATE ON conversations, messages, turn_events, feedback, answer_cache, outbox, langfuse_usage TO fa_app` (0003:79-80); `GRANT SELECT ... TO fa_eval` (0003:82-83).
- policies: `conversations_app` FOR ALL fa_app USING (tenant own AND user_id = app.user_id) WITH CHECK (same AND tenant <> public); `conversations_eval`, `conversations_eval_pin` (0003 `_policies()`, `_OWN_SUBJECT`).

messages (0002:158-176): `tenant_id`, `id uuid`, `conversation_id uuid NOT NULL`, `turn_id uuid NOT NULL`, `role text NOT NULL`, `content text NOT NULL`, `status text NOT NULL CHECK (status IN ('complete','refused','interrupted','failed'))`, `model text`, `prompt_version text`, `citations jsonb`, `retrieval_chunk_ids uuid[]`, `retrieval_degraded boolean NOT NULL DEFAULT false`, `usage jsonb`, `refusal_code text`; PK (tenant_id,id); FK (tenant_id,conversation_id) -> conversations (line 175).
- No `created_at`, no sequence or order column, no `updated_at`.
- grants: fa_app SELECT,INSERT,UPDATE (0003:79-80); `GRANT SELECT ON messages TO fa_worker` (0003:90).
- policies: `messages_app` FOR ALL fa_app USING (`_OWN_MESSAGE`: own tenant AND EXISTS conversation with user_id = app.user_id) WITH CHECK (same AND tenant <> public); `messages_worker` FOR SELECT fa_worker USING (own tenant).

turn_events (0002:178-189): `tenant_id`, `turn_id uuid NOT NULL`, `seq integer NOT NULL`, `user_id uuid NOT NULL`, `event text NOT NULL`, `data jsonb NOT NULL`, `request_hash text`, `expires_at timestamptz NOT NULL`; PK (tenant_id, turn_id, seq); FK (tenant_id,user_id) -> users. No FK to messages (comment line 177: "No FK to messages: seq 0 is inserted before the message exists"). No `created_at`.
- grants: fa_app SELECT,INSERT,UPDATE (0003:79-80); fa_eval SELECT (0003:82-83). No fa_worker grant on turn_events.
- policies: `turn_events_app` FOR ALL fa_app USING `_OWN_SUBJECT` (tenant own AND user_id = app.user_id), WITH CHECK adds tenant <> public; `turn_events_eval`, `turn_events_eval_pin`.

answer_cache (0002:190-197, UNLOGGED): `tenant_id`, `cache_key text NOT NULL`, `answer text NOT NULL`, `citations jsonb NOT NULL`, `source_document_ids uuid[] NOT NULL`, `expires_at timestamptz NOT NULL`; PK (tenant_id, cache_key).
- grants: fa_app SELECT,INSERT,UPDATE (0003:79-80); fa_worker DELETE, and SELECT on (tenant_id, cache_key, source_document_ids, expires_at) (0003:86-89).
- policies: `answer_cache_app` FOR ALL fa_app own tenant, check own not public; `answer_cache_worker` ALL fa_worker own tenant.

outbox (0002:209-220): `tenant_id`, `id uuid`, `aggregate_id uuid NOT NULL`, `aggregate_seq bigint NOT NULL`, `event_type text NOT NULL`, `schema_version integer NOT NULL`, `payload jsonb NOT NULL`, `created_at timestamptz NOT NULL DEFAULT now()`, `published_at timestamptz`; PK (tenant_id, id).
- grants: fa_app SELECT,INSERT,UPDATE (0003:79-80); fa_eval SELECT; fa_worker SELECT,UPDATE (0003:85), DELETE? no (0003:86 fa_worker INSERT only for erasure tables).
- policies: `outbox_app` FOR ALL fa_app own tenant with check not public; `outbox_worker` ALL fa_worker own tenant.

embedding_generations (0002:32-38): `gen smallint PK`, `model_id text NOT NULL`, `dim integer NOT NULL`, `status text NOT NULL CHECK (building|validating|active|retired)`. Grants: fa_app/fa_eval SELECT (0003:77); fa_worker UPDATE (status) (0003:93); 0005:23 `GRANT SELECT (gen, model_id, dim, status)` to fa_worker; policy `embedding_generations_select_worker` (0005:25-26, USING true).

corpus epoch: only `tenants.corpus_epoch` (0002:45). No separate table, no `public_corpus_epoch` column. The Python cache key takes `user_corpus_epoch` and `public_corpus_epoch` as parameters (`backend/src/cache/answer_cache.py:65-66`, `:83-84`).

Helper macros (0003:25-37): `_TENANT = "current_setting('app.tenant_id')::uuid"` (25), `_USER` (26), `_ROLE` (27), `_OWN = "tenant_id = {_TENANT}"` (31), `_OWN_NOT_PUBLIC` (34), `_OWN_SUBJECT = "{_OWN} AND user_id = {_USER}"` (39).

## (3) Columns asked by the ticket
answer: messages has `created_at`? NO. Any order column? NO (no created_at, no seq, no sort column). `turn_id` YES. `status` YES with values `complete, refused, interrupted, failed` only (no `done`, `running`). `citations` YES (jsonb, nullable). `model` YES (text, nullable). `refusal_code` YES (text, nullable). `retrieval_degraded` YES (boolean NOT NULL DEFAULT false). turn_events: `expires_at` YES (NOT NULL), `data` YES (jsonb NOT NULL), `seq` YES (integer NOT NULL), `created_at` NO. tenants.llm_egress_ack YES boolean NOT NULL DEFAULT false. documents.licence_class YES text NOT NULL; documents.title YES text NOT NULL.
evidence: `backend/migrations/versions/0002_v3_schema.py:162-170` (messages status/model/citations/retrieval_degraded/refusal_code, quoted "status text NOT NULL / CHECK (status IN ('complete', 'refused', 'interrupted', 'failed'))"); `0002_v3_schema.py:178-189` (turn_events: "data jsonb NOT NULL", "expires_at timestamptz NOT NULL"); `0002_v3_schema.py:48` "llm_egress_ack boolean NOT NULL DEFAULT false"; `0002_v3_schema.py:65` "title text NOT NULL"; `0002_v3_schema.py:69` "licence_class text NOT NULL".

Status values on the table ("done", "running" from the ticket's turn_events data.status): the ticket keeps status in `turn_events.data` (jsonb), not a column. The `messages.status` CHECK does not allow `done`; the ticket maps `done` to message `complete`. Consistent.

## (4) Rows fa_app may UPDATE
answer: fa_app holds UPDATE on conversations, messages, turn_events, feedback, answer_cache, outbox, langfuse_usage. RLS limits the rows: messages and conversations to the principal's own conversations; turn_events to rows with user_id = the principal (tenant own, not public). No column-level UPDATE grant exists for these tables, and no trigger was checked (triggers not searched in this run). Seq 0 "only the api" rule is not enforced by the grant.
evidence: `backend/migrations/versions/0003_roles_rls.py:79-80` "GRANT SELECT, INSERT, UPDATE ON conversations, messages, turn_events, feedback, answer_cache, outbox, langfuse_usage TO fa_app"; `0003_roles_rls.py` `_OWN_SUBJECT` (line 39) and `_OWN_MESSAGE` (lines 40-44).

## (5) Principal and scope
answer: `get_principal(request, credentials) -> Principal` (async). `get_principal_session(request, principal) -> AsyncIterator[AsyncSession]` (async generator, uses app.state.db). `scope_session(session, principal) -> None` is in principal.py. Principal fields: `tenant_id: uuid.UUID`, `user_id: uuid.UUID`, `sub: str`, `role: str`, `tier: int`, `jurisdictions: tuple[str, ...]`, `home_cell: str = ""`.
evidence: `backend/src/auth/principal.py:42-48` "class Principal: tenant_id ... user_id ... sub ... role ... tier ... jurisdictions ... home_cell: str = ''"; `principal.py:110` "async def get_principal(" ; `principal.py:139` "def scope_session(session: AsyncSession, principal: Principal) -> None:"; `principal.py:155` "async def get_principal_session(".

## (6) app.state.db and app.state.redactor
answer: both are set in the lifespan of `main.py`. db at line 55 (`build_engine(settings)`), redactor at line 70 (`create_redactor(settings)`). `app.state.valkey` does not exist on origin/master.
evidence: `backend/src/main.py:55` "app.state.db = build_engine(settings)"; `main.py:70` "app.state.redactor = create_redactor(settings)".
Lifespan (`main.py:44-86`) also builds `app.state.llm_client = anthropic.AsyncAnthropic(...)` at lines 73-76 (`main.py:9` "import anthropic"), which E2 must replace.
Exception handlers (`main.py:106-121`): `app.add_exception_handler(FinAdvisorError, finadvisor_exception_handler)` (112); auth errors (113-114); `app.add_exception_handler(Exception, unhandled_exception_handler)` (115).
- `finadvisor_exception_handler` (`main.py:137-151`): status from `_ERROR_STATUS_MAP` (only AuthorizationError 403, else 500); body `{"error": type(exc).__name__, "detail": str(exc)}` (line 148-151, "content={"error": type(exc).__name__, "detail": str(exc)}").
- `unhandled_exception_handler` (`main.py:154-166`): 500, body `{"error": "InternalServerError", "detail": "An unexpected error occurred."}`.
- `auth_exception_handler` (`main.py:124-134`): body `{"error": {"code", "message", "request_id", "retryable"}}`.
- `request_logging_middleware` (`main.py:169-200`) returns the same 500 shape as unhandled.

## (7) Gate and retrieval interfaces
answer: `gate(passages, config=None) -> GateDecision` (gate.py:89) calls `decide(passages, score_min, gap_min) -> GateDecision` (gate.py:70). `GateDecision.reason` is `Literal["OK", "LOW_CONFIDENCE", "DEGRADED"]`; no `retrieval_only` and no `similarity` / `floor` parameter exist. `decide` returns `DEGRADED` (answer=True) when no passage has a rerank score (gate.py:74-78), and `LOW_CONFIDENCE` when partly scored (gate.py:79-80). `Passage` has no `title` field; `RetrievalResult` has only `passages` and `degraded`; no `embed_gen`, no `top_similarity`.
evidence: `backend/src/retrieval/gate.py:30` "reason: Literal["OK", "LOW_CONFIDENCE", "DEGRADED"]"; `gate.py:70` "def decide(passages: Sequence[Passage], score_min: float, gap_min: float) -> GateDecision:"; `gate.py:89` "def gate(passages: Sequence[Passage], config: GateConfig | None = None) -> GateDecision:"; `gate.py:77-78` "# ASSUMPTION: the arch does not say, so only an empty result refuses." / "return GateDecision(answer=True, reason="DEGRADED", ...)"; `backend/src/retrieval/interfaces.py:19-31` class Passage (chunk_id, doc_version, section_path, text, rrf, rerank_score, parent_id, retrieval_degraded); `interfaces.py:34-38` class RetrievalResult "passages: list[Passage]" / "degraded: bool".
Retriever: `backend/src/retrieval/retriever.py:100` "async def retrieve(self, principal: Principal, query: str, as_of: date) -> RetrievalResult:".

## (8) src/errors.py
answer: exists. Classes: `FinAdvisorError(Exception)`, `AuthorizationError`, `AuthenticationError` (401 by handler), `AuthUnavailableError` (503), `WrongCellError` (421), `DirectoryInvalid`. No `UNAVAILABLE`, `BUSY`, `NOT_FOUND`, `INPUT_TOO_LONG`, `GUARD_ERROR`, `IDEMPOTENCY_KEY_REUSED`, `UPSTREAM_INTERRUPTED` class. Body shape: two shapes (see (6)).
evidence: `backend/src/errors.py` (whole file; "class FinAdvisorError(Exception): ..."; "class WrongCellError(FinAdvisorError):" with docstring "421: the caller's tenant is homed in another cell (ADR-049)."); `main.py:37-41` `_AUTH_ERRORS` table with codes UNAUTHENTICATED, UNAVAILABLE, WRONG_CELL.

## (9) Dependencies and fastapi.sse
answer: pyproject asks `fastapi >=0.115.0`, `uvicorn >=0.30.0 [standard]`, `sse-starlette >=2.0.0`. Lock: fastapi 0.136.1, starlette 1.11.2, sse-starlette 3.4.4, uvicorn 0.47.0. The ticket's pin `fastapi==0.168.1` is not in the lock. Whether fastapi 0.136.1 ships `fastapi.sse`: UNVERIFIED (no installed package or wheel contents were read; the lock only names the version).
evidence: `backend/pyproject.toml:9` "fastapi = ">=0.115.0""; `pyproject.toml:10` "uvicorn = {version = ">=0.30.0", extras = ["standard"]}"; `pyproject.toml:18` "sse-starlette = ">=2.0.0""; `backend/poetry.lock:869-870` 'name = "fastapi" / version = "0.136.1"'; `poetry.lock:2894-2895` 'name = "sse-starlette" / version = "3.4.4"'; `poetry.lock:2917-2918` 'name = "starlette" / version = "1.11.2"'; `poetry.lock:3005-3006` 'name = "uvicorn" / version = "0.47.0"'.

## (10) config.py keys
answer: `SSE_PING_S`: no. `TURN_DEADLINE_S`: no. `SIMILARITY_FLOOR`: no. `ANSWER_CACHE_TTL_S`: YES (int, default 86400, gt=0). `RERANK_TOP_N`: YES (int, default 6, ge=6, le=100). Searched backend/, docs/, .env.example, docker-compose.yml.
evidence: `backend/src/config.py:117` "rerank_top_n: int = _env("RERANK_TOP_N", default=6, ge=6, le=100)"; `config.py:174` "answer_cache_ttl_s: int = _env("ANSWER_CACHE_TTL_S", default=86400, gt=0)"; `git grep -nE "SSE_PING|TURN_DEADLINE|SIMILARITY_FLOOR" origin/master -- backend docs .env.example docker-compose.yml` -> no hit.

## (11) Outbox writer, turn.completed, schemas/events
answer: No outbox writer exists in backend/src (only the RLS mapping `"outbox": _SHARED`). No `turn.completed` string anywhere on origin/master. No `schemas/events/` directory.
evidence: `backend/src/db/rls.py:43` "\"outbox\": _SHARED,"; `git grep -n "turn\.completed" origin/master` -> no hit; `git ls-tree -r --name-only origin/master | grep ^schemas` -> no hit.

## Not found
- Searched `git ls-tree -r --name-only origin/master backend/src`, `docs`, `backend/tests`: none of `backend/src/chat_pipeline/`, `backend/src/llm_gateway/` (incl. budget.py, gateway.py), `backend/src/api/chat.py`, `docs/contracts/sse-events.json`, `backend/tests/chat_pipeline/`, `backend/tests/integration/test_chat.py`, `backend/tests/llm_gateway/test_retry_top_up.py`.
- `app.state.valkey`: `git grep -n valkey origin/master -- backend/src` -> no hit.
- `SSE_PING_S`, `TURN_DEADLINE_S`, `SIMILARITY_FLOOR`: no hit in config.py, .env.example, docker-compose.yml.
- `RetrievalResult.embed_gen`, `RetrievalResult.top_similarity`: not in interfaces.py (lines 34-38).
- `gate` `retrieval_only` reason and `similarity`/`floor` parameters: not in gate.py.
- `Budget` protocol, `Reservation`, `AlwaysAllowBudget`: no hit in backend/src.
- `messages` created_at / order column; `turn_events` created_at: not in 0002.
- Error classes `NOT_FOUND`, `BUSY`, `UNAVAILABLE` (as a turn error), `INPUT_TOO_LONG`, `GUARD_ERROR`, `IDEMPOTENCY_KEY_REUSED`, `UPSTREAM_INTERRUPTED`: not in errors.py.
- `Passage.title`: not in interfaces.py (the ticket fills title from documents).
- `fastapi==0.168.1` pin: not in pyproject.toml or poetry.lock (lock has 0.136.1).
- Searched: `git grep` over origin/master for the names above in `backend/`, `docs/`, `.env.example`, `docker-compose.yml`, plus `git ls-tree` for file paths.

## Stale or conflicting on origin/master (for epico, no judgement)
- `backend/src/main.py:70-76` builds the Anthropic client (`anthropic.AsyncAnthropic`) in lifespan; the ticket says lifespan builds KongTransport, LLMGateway, EmbedClient, LunaRerankClient.
- `backend/src/main.py:124-134` (auth) and `main.py:148-151` (FinAdvisor) return two different error bodies; ticket wants the 06 6.1 envelope with fixed messages.
- `backend/src/retrieval/gate.py:81` uses the top1-to-sixth gap; the ticket's gate signature is `gate(passages, config, similarity=..., floor=...)`.
- `backend/pyproject.toml:18` `sse-starlette >=2.0.0` vs the ticket's "sse-starlette 3.6".
- `backend/src/config.py:103-105` LLM_MODEL_* default to Anthropic model names; ticket wants OpenAI only via Kong.

## Files changed
(path; exists on origin/master?)
- backend/src/chat_pipeline/__init__.py: NO (new)
- backend/src/chat_pipeline/pipeline.py: NO (new)
- backend/src/chat_pipeline/sse.py: NO (new)
- backend/src/chat_pipeline/sse_schema.py: NO (new)
- backend/src/chat_pipeline/turn_stream.py: NO (new)
- backend/src/llm_gateway/budget.py: NO (new)
- backend/src/api/chat.py: NO (new)
- docs/contracts/sse-events.json: NO (new)
- backend/tests/chat_pipeline/: NO (new)
- backend/tests/integration/test_chat.py: NO (new)
- backend/src/config.py: YES (change; SSE_PING_S, TURN_DEADLINE_S, SIMILARITY_FLOOR absent)
- .env.example: YES (change)
- docker-compose.yml: YES (change, x-backend-env)
- backend/src/llm_gateway/gateway.py: NO (ticket says change; the file does not exist, so E2-T6 must create it first)
- backend/src/retrieval/gate.py: YES (change; no retrieval_only, no similarity/floor)
- backend/tests/unit/test_gate.py: YES (change)
- backend/src/main.py: YES (change; lifespan builds Anthropic client today)
- backend/src/retrieval/interfaces.py: YES (change; no embed_gen, top_similarity)
- backend/src/retrieval/retriever.py: YES (change)
- backend/tests/test_service_gate.py: YES (change, ADDED_INTEGRATION)
- backend/pyproject.toml: YES (change; fastapi pin 0.168.1 not present)
- backend/poetry.lock: YES (change)
- backend/tests/llm_gateway/test_retry_top_up.py: NO (new; the llm_gateway dir is missing)
- backend/src/api/ (the router) also needs main.py include_router: api/probes.py only exists
- app.state.valkey (E2-T10): NO (E2-T10 has not landed on origin/master)
