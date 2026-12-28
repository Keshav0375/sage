> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 6. Interfaces and contracts (v3, AWS)

Source: decision-v3 D3, D5, D11, D21, D22, D27, D28 and [decision-v3.1](../../library/research/r5/decision-v3.1.md) D29-D40 (ADR-054 to ADR-057; ruling R4 is reversed); tables in [05](05-data-model-and-storage.md); config keys in [12.10](12-ai-system.md) and [13.8](13-evaluation-and-llmops.md). Route shapes marked "carried from v2" are the v2 HTTP shape with the GCP parts replaced (git history has the full v2 text); anything v2 had that decision-v3 does not mention is TBD (not in decision-v3). The v2 Kafka topic catalogue, Identity Platform tenant discovery, Model Armor, `X-Serverless-Authorization`, the v2 rate-limit design, deletion-request API, acl-change API, tools catalogue and `cells.json` runtime are superseded (ADR-040 to ADR-049).

<a id="61-http-api-v1-served-by-api-behind-kong-same-origin-as-the-spa-through-cloudfront"></a>
### 6.1 HTTP API v1 (served by `api`; same origin as the SPA through CloudFront)

All `/v1` routes require `Authorization: Bearer <Cognito ID token>` (D21). The api verifies iss, aud, `token_use`, exp against cached JWKS and takes `custom:tenant_id` from the token; the role comes from `users`, and `custom:role` never authorizes (D21). Errors are JSON `{"error": {"code", "message", "request_id", "retryable"}}` with a stable code and a fixed message, never exception text. The two edge bodies below have no `request_id`. `X-Request-Id` is returned (edge jobs: [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)).

| Method and path | Role | Request | Response |
|---|---|---|---|
| `GET /v1/me` | any | none | `{user_id, tenant_id, display_name, role, tier, jurisdictions}` (carried from v2; `licenses` TBD) |
| `POST /v1/chat` | any | header `Idempotency-Key` (required); body `{conversation_id?, message, as_of?}` | `text/event-stream` (6.2); 409 `IDEMPOTENCY_KEY_REUSED` on a different body (insert `turn_events` seq 0 `ON CONFLICT DO NOTHING`, 12.2 stage 3); while the turn runs, a POST retry returns its resume stream; 429 `RATE_LIMITED` with `Retry-After` (Request limits below) |
| `GET /v1/chat/{turn_id}/events` | owner | header `Last-Event-ID` | resume from `Last-Event-ID` (6.2) |
| `GET /v1/conversations`, `GET /v1/conversations/{id}`, `GET /v1/conversations/{id}/messages`, `DELETE /v1/conversations/{id}` | owner | `?cursor` | own conversations, messages with redacted citations; delete = 204 (carried from v2). List: `{items: [{id, title, created_at, updated_at}], next_cursor}`, 20 per page. Messages: `{items: [{id, turn_id, role, content, status, citations, refusal_code, retrieval_degraded, created_at, feedback_score}], next_cursor}`. Another user's id = 404. ASSUMPTION for the field names; E2-T17 fixes them in the contract |
| `POST /v1/messages/{id}/feedback` | owner | `{score: -1 or 1, comment?}` | 204 (carried from v2). One row per user and message; the last one wins (ASSUMPTION) |
| `POST /v1/client-events` | any | body of [17.12](17-frontend.md#1712-frontend-errors-page-speed-link-to-backend-traces) | 204; 422 unknown field; 429 |
| `GET /healthz` | none | none | liveness; ALB health check (09.6) |
| `GET /readyz` | none | none | readiness checks of [9.6](09-observability.md#96-health) |

Admin, escalation and quarantine routes: TBD (not in decision-v3). Tenant discovery by URL slug is not needed: Cognito has one pool and the tenant comes from the token claim (D21).
Error codes (from 12.2 and 12.12): `UNAUTHENTICATED` 401, `FORBIDDEN` 403, `INPUT_TOO_LONG` 413 (api and WAF size rule), `NOT_FOUND` 404 (ALB default rule and api), `RATE_LIMITED` 429 with `Retry-After` (api per user or tenant, or the api fuse; Request limits below), `BUSY` 429 (queue full), `GUARD_ERROR` (Presidio failed, fail closed), `UNAVAILABLE` 503, `WRONG_CELL` 421 (D27), SSE `error UPSTREAM_INTERRUPTED`, retryable (the model provider or Kong fails after the first token, 12.4; or a resume cannot be completed, 6.2); the client retries with a new `Idempotency-Key`. A tenant over its budget gets the cached answer if there is one, else passages only, not an error ([9.5](09-observability.md#95-spend-control)).

**Edge error bodies.** The WAF size rule answers a custom 413 and the ALB default rule answers a fixed 404, both as JSON in our error shape: 413 `INPUT_TOO_LONG` and 404 `NOT_FOUND`, neither retryable. These two bodies have no `request_id`. The SPA shows its general error for any body that it cannot read. ESTIMATE of work: small; it belongs to the WAF, ALB and SPA error tickets.

**Request limits** (D47, ADR-064):

| Level | Limit | On excess |
|---|---|---|
| WAF, per IP (prod only) | value in [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22) row 5 | blocked by WAF |
| api fuse, per task | values and owner in [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22) row 5 | 429 |
| api, after the token check | 6/min per user (`RATE_LIMIT_USER_PER_MIN`; 120 only in a demo environment during the end-to-end quality run), default 120/min per tenant (`RATE_LIMIT_TENANT_PER_MIN`); one-minute windows (up to 2x at a window edge, accepted); if Valkey is down, allow and alarm | 429 `RATE_LIMITED` with `Retry-After` |

The 6/min user limit counts `POST /v1/chat` only. Client events have their own limit of 10/min ([17.12](17-frontend.md#1712-frontend-errors-page-speed-link-to-backend-traces)).

**Contract files.** `docs/contracts/openapi.json`, `docs/contracts/sse-events.json` and the examples are made from the api. The owner text is in [17.4](17-frontend.md#174-api-contract). `openapi_url` is off outside local use.

Counter keys: [04 4.13](04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058). In prod CloudFront reaches the public ALB over HTTPS only (own domain, ACM certificate).

### 6.2 SSE event contract (D5)

`Content-Type: text/event-stream`. Each event has `id: <seq>` (consecutive within a turn, held in the Valkey resume stream; in Postgres `turn_events` keeps only seq 0, the idempotency row), `event: <name>` and a JSON `data:`; the client reconnects with `Last-Event-ID` to the resume route. Events (D5):

| Event | Notes |
|---|---|
| `meta` | turn id, `message_id`, `conversation_id`, `as_of` applied, `retrieval_degraded` flag |
| `status` | one step of the work starts or ends: `{stage, state, duration_ms?, facts?}` (ADR-081). `stage`: `checking`, `searching`, `reranking`, `deciding`, `answering`, `verifying`. `state`: `start`, `done`, `skipped`, `failed`. `facts`: counts and flags, and the titles of the kept sources on `deciding`. Never question text, answer text, a dropped sentence, a prompt or a model name |
| `delta` | output text, released sentence by sentence after the verifiers pass |
| `citation` | emitted after the sentence verifies; chunk id and range; the api computes the range from where the model's quote matches the chunk |
| `refusal` | `NO_FIRM_DOCUMENTATION` (gate failed; costs the rerank call, about $0.001, ESTIMATE), `INSUFFICIENT_CONTEXT` (`sufficient=false`), `UNVERIFIED` or policy refusals; escalate offer |
| `degraded` | a lower model tier or retrieval-only mode is serving |
| `error` | code and `retryable`; stream ends |
| `done` | last event, `finish_reason` |

The event schemas are exported to `docs/contracts/sse-events.json`. Clients ignore unknown events and unknown fields.

Ping and timeouts: [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22) row 7; retry only before the first token (D5). The `citation` fields no longer depend on a spike (D37, [12.4](12-ai-system.md)); the 8 events are unchanged. The v2 `tool`, `notice`, `footer` and `turn` events are not in D5: TBD (not in decision-v3).

**Resume** (`GET /v1/chat/{turn_id}/events`, D46, ADR-063; both profiles). Key, TTL (10 min), entry ids and Valkey timeouts: [04 4.13](04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058).
1. Read the turn row in Postgres under RLS first (ownership), then the Valkey stream.
2. Require consecutive `seq`. On a gap (failover or eviction) stop reading, then replay the saved message or return `error UPSTREAM_INTERRUPTED`, retryable. Never send `done` after a gap.
3. The producer adds a heartbeat entry every 10 s; the reader does not send it on. No entry for 30 s = the producer died: look for the saved message in Postgres and replay it; only if there is none, send `UPSTREAM_INTERRUPTED`, retryable.
4. Valkey down or the stream gone: the live stream goes on; resume replays the saved message, or returns the retryable error.
5. After a retryable error the client retries with a new `Idempotency-Key`.

### 6.3 Model-facing contract (D1, D3, D37)

No tool loop on the default path: retrieval is run first by the workflow and its passages are sent in the prompt, labelled `S1`..`S6` (the api maps a label to `chunk_id@doc_version`); retrieved text is untrusted and spotlighted (D3, D6). The model returns a streamed JSON object with a strict schema, `sufficient` first:

`{"sufficient": bool, "sentences": [{"text": str, "citations": [{"source": "S1".."S6", "quote": str}]}]}`

`sufficient=false` gives `refusal INSUFFICIENT_CONTEXT`. A sentence reaches the browser only when its object is complete and the verifiers pass ([12.4](12-ai-system.md), 12.5). Requests send `stream_options: {include_usage: true}` and `store: false` (UNCONFIRMED through Kong). Same contract for terra and luna. Degraded answers use the same quotes and verifiers; `verification: partial` means only that sentences were dropped. Tools exist only in the flagged exploratory `AGENTIC_FOLLOWUP` arm (max 2 extra rounds, default off, D1); their definitions: TBD (not in decision-v3). Tools never accept `tenant_id`, tier or jurisdiction; those come from the principal (RLS, D13).

### 6.4 Outbox event contract (D28; Kafka is a later lane, ADR-046)

| Rule | Value |
|---|---|
| Identity | UUIDv7 `event_id` (idempotency key) |
| Order | `(aggregate_id, aggregate_seq)` |
| Delivery | at-least-once |
| Schema | JSON Schema per event type in `schemas/events/` (not the S3 `events/` prefix) |
| Payload | ids and hashes only, no text |
| Partition key | `tenant_id:aggregate_id` |
| Relay read | rows with `xmin < pg_snapshot_xmin(pg_current_snapshot())` so commit-order gaps cannot reorder; cost: relay lag of the longest open transaction |

The `worker` container is the standing relay (D18). No Kafka runtime, Schema Registry or topic catalogue in v3 (ADR-046).

<a id="65-kong-routes-and-plugins-oss-395-db-less-edge-only-d22-r4"></a>
### 6.5 Kong routes and plugins (OSS 3.9.5, DB-less; D22, D29, D33, D34, ADR-054)

Kong serves the model egress `/llm/*` only (ADR-070, ADR-071); it has no user route. OSS plugins plus one custom plugin; no Enterprise plugins, no licence, no JWT verification. Kong returns 404 for any path not listed. Which plugins load unlicensed and the SSE behaviour are spike S-K1 (D26). Gateway audit goes to CloudWatch Logs and S3 (ADR-041); the field whitelist (no `Authorization`, no bodies, no query strings) is carried from v2. User request limits are not Kong's: [6.1](#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront).

**Model egress** (api, worker or job -> internal ALB -> Kong -> OpenAI; ingest and eval-probe use their sidecar). Plugins on each of the five routes: `key-auth`, `rate-limiting`, `ai-proxy`, `langfuse-tracer`.

| Route | Model | `ai-proxy` | Present |
|---|---|---|---|
| `/llm/answer` | `gpt-6.1-terra` | `provider: openai`, `route_type: llm/v1/chat` | always |
| `/llm/degrade` | `gpt-6-luna` | same | always |
| `/llm/aux` | `gpt-6-luna` (rerank, summary, contextual prefix) | same | always |
| `/llm/offline` | `gpt-6.2-sol` | same | local and the GitHub runner in `eval-run` and `golden-gen` only, never inside AWS (`KONG_OFFLINE_ROUTE_ENABLED`) |
| `/llm/embeddings` | `text-embedding-3-small` | `route_type: preserve`, `upstream_path: /v1/embeddings` | always |

- `ai-proxy` in 3.9 fixes one model per plugin and has no embeddings route type (`llm/v1/embeddings` needs 3.11), so each route has one model, and embeddings use `preserve` (UNCONFIRMED; fallback: a plain Kong service with `request-transformer` that adds the key). Balancing across models needs `ai-proxy-advanced` (licence), so `llm_gateway` picks the route. Evidence: https://developer.konghq.com/plugins/ai-proxy/ and Kong source at tag 3.9.1 (`kong/llm/schemas/init.lua`, `kong/llm/plugin/shared-filters/normalize-request.lua`, `kong/llm/drivers/openai.lua`; read, not run on 3.9.5: UNCONFIRMED, S-K1).
- **Access:** not reachable from the internet ([08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)). `key-auth` requires the consumer key (held by api, worker and jobs), with `hide_credentials: true` so it is not sent to OpenAI. The header that carries the key is TBD; E2-T5 sets it. Plan test: the public ALB has no Kong target and its default action is a fixed 404.
- **Body size:** set `ai-proxy` `max_request_body_size` and the Kong body buffer to 1 MB (ASSUMPTION); plugin default UNCONFIRMED (S-K1).
- **Limits:** Kong retries = 0 on `/llm/*`; retries ([12.4](12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057)), breaker, degrade, concurrency and the per-tenant budget ([9.5](09-observability.md#95-spend-control)) stay in `llm_gateway`; OpenAI token limits are in [12](12-ai-system.md). `rate-limiting` counts requests, not tokens; on `/llm/*` it stays `local`, per replica, a loop guard only, and must allow the ingest load. The `kong` service sets `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000` per route (ESTIMATE); the job sidecars set 600.
- **Keys and config:** the OpenAI key lives only in Kong (Kong `env` vault reference); chat, ingest and evals each use their own OpenAI project and key with a project limit (D50, ADR-067). `kong.yml` is a template in git, built into the arm64 image (D18, 14.1); the entrypoint renders the optional `/llm/offline` route and the consumer key from env. CI runs `kong config parse` on every rendered variant.
- **Stream timeouts:** internal ALB idle 120 s; Kong service read and write 65,000 ms; retries 0; `response_buffering=false`; `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s`, so Kong closes idle connections after the ALB does (the 3.9.5 default is not checked). The api deadline of 60 s is the real limit.
- **Health and config:** ALB health check on port 8100 `/status/ready` (503 without a valid config), with `KONG_STATUS_LISTEN=0.0.0.0:8100`; admin API off. A config change is a new image digest and a rolling deploy, with no `/config` push ([15](15-images-and-rollback.md)). Upgrade: bump the base digest within 3.9.x, demo gate, rolling deploy. Rollback: previous manifest. Drain and replicas: [07 7.0](07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery).
- **Run-task:** ingest and eval-probe task definitions have two containers, `kong` (sidecar, `essential=false`) and the job (`essential=true`, `dependsOn` kong HEALTHY; the sidecar's container health command is `kong health`, ASSUMPTION, E7-T8 tests it); the task ends when the job ends. Migrate and drills need no sidecar; drills call the `kong` service. The `eval-probe` sidecar serves only retrieval, rerank and answer calls and keeps `KONG_OFFLINE_ROUTE_ENABLED=false`. The `worker` makes no model call for ingest or relay; its only model call is the sampled online judge ([13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation)), through the `kong` service.

**`langfuse-tracer` contract** (custom Lua plugin, D34):

| Item | Rule |
|---|---|
| Location | `kong/plugins/langfuse-tracer/` (FinAdvisor repo), baked into the Kong image, `KONG_PLUGINS=bundled,langfuse-tracer`; unit tests against a stub Langfuse |
| Scope | one Langfuse generation per `/llm/*` call |
| `access` | reads `X-FA-Request-Id`, `X-FA-Prompt-Version`, `X-FA-Tenant-Hash` and `X-FA-Trace-Sample`, and removes every `X-FA-*` header before the call goes upstream, so OpenAI never gets them; reads `traceparent` (joins the api's trace) |
| `body_filter` | reads the `usage` object itself and the time of the first chunk (in 3.9.1 the OpenAI stream handler returns no token metadata, `normalize-sse-chunk.lua`); the api always sends `include_usage` |
| `log` | puts one record in a bounded `kong.tools.queue`; batch export as OTLP HTTP/JSON to Langfuse `/api/public/otel/v1/traces` (https://langfuse.com/integrations/native/opentelemetry) |
| Fields | route, model, prompt/cached/completion tokens, cost (per-route prices in the plugin config), latency, time to first chunk, HTTP status, `prompt_version`, `request_id`, hashed tenant. Never prompt, passage or answer text ([09](09-observability.md)) |
| Failure | never delays or fails a model call; queue full: drop + counter |
| Boundary | the api keeps the Langfuse SDK for pipeline spans and scores and emits no generation spans. Plugin generations count toward the Langfuse units; the plugin follows the sample flag `X-FA-Trace-Sample: 1\|0` that the api sends on `/llm/*` (absent = 1), so it samples the same traces as the SDK ([9.3](09-observability.md#93-langfuse-hobby-and-unit-budget)). `llm_ledger` in Postgres is the spend truth |

### 6.6 Configuration keys

Names and defaults are owned by the component files: AI gateway, cache, SSE, retrieval and cost keys in [12.10](12-ai-system.md); eval keys in [13.8](13-evaluation-and-llmops.md); observability keys in [09](09-observability.md). Secrets come from SSM SecureString through ECS `secrets` (D23), split by container:
- `api`: `KONG_LLM_API_KEY`, Langfuse keys, DB password. No provider key. Fuse limits (not secrets): `RATE_LIMIT_FUSE_CHAT_PER_MIN`, `RATE_LIMIT_FUSE_RESUME_PER_MIN`, `RATE_LIMIT_FUSE_OTHER_PER_MIN` ([08 8.11](08-security-and-privacy.md#811-config-keys-failure-modes-and-done-checks)). `RATE_LIMIT_CLIENT_EVENTS_PER_MIN` (not a secret).
- `worker`: `KONG_LLM_API_KEY`, Langfuse keys (ASSUMPTION: for the judge scores), DB password. No provider key.
- jobs that call models: `KONG_LLM_API_KEY`. No provider key.
- `migrate` only, optional: `DB_ADMIN_USER` (environment) and `DB_ADMIN_PASSWORD` (secret), used only while the role `fa_owner` does not exist ([05 5.4](05-data-model-and-storage.md#54-roles-d13)). `ingest`, `erase`, `erasure-replay` and the erasure drill: `ERASURE_HASH_SALT`.
- `kong`: `OPENAI_API_KEY` (the key of its own OpenAI project: chat in the service, ingest or eval in those jobs), `KONG_LLM_API_KEY` (same value), `KONG_LLM_API_KEY_NEXT` (kong containers, optional: the second consumer credential during a rotation), `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`.
 No secret defaults in code: missing config fails boot (carried from v2).

**Model endpoint and runtime keys** (v3.3):
- `KONG_LLM_BASE_URL` (api, worker, drills): `https://<internal ALB name>/llm` in prod, `http://<internal ALB name>/llm` in the demo. The config accepts `http` only for `localhost`, the compose and `kind` service names of Kong, and `internal-*.elb.amazonaws.com`; every other host needs `https`. Ingest and eval-probe jobs point at their own sidecar: `http://localhost:8000/llm`. In the demo sidecar fallback ([ADR-075](../decision-logs.md#adr-075-demo-runs-the-real-kong-path)) Kong shares a task with the api, so it listens on 8001 and `KONG_LLM_BASE_URL=http://localhost:8001/llm`; its health command is the same `kong health` (6.5).
- `kong` listens on 8000 (proxy; 8001 only in the demo sidecar fallback) and 8100 (status). In compose, host port 8100 maps to container port 8000: local only.
- `kong`: `KONG_STATUS_LISTEN=0.0.0.0:8100`, `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s`, `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000` in the `kong` service, 600 in the job sidecars.
- `api`: `API_WORKERS` = vCPU count (ASSUMPTION used by the scaling and fuse arithmetic).

**Parameter names and rotation.** A rotated secret gets a **new** SSM parameter name (for example `.../openai/v2`), then a new task definition; an old task definition keeps reading its old key. The Terraform variables `secret_versions` (live versions per name) and `secret_current` (the version that task definitions read) pick the SSM version. This also holds for `KONG_LLM_API_KEY` (inference; test in compose), where Kong accepts two credentials for one consumer (the second is `KONG_LLM_API_KEY_NEXT`): deploy Kong, then the callers, and remove the old one after the 7-day window. To roll back this secret, set `KONG_LLM_API_KEY_NEXT` to the new key and `secret_current` back to the old version in one change, so Kong accepts both while the callers go back. A new key needs new tasks, because Kong OSS has only the `env` vault. Revoke the old key after the 7-day rollback window (ASSUMPTION); revoke a leaked key at once. Owner of the procedure: [08 8.4](08-security-and-privacy.md#84-secrets-and-keys-d23).

Keys added by v3.2 (same value in both profiles): `RERANK_CANDIDATES=15`, `RERANK_TIMEOUT_MS=1500`, `SIMILARITY_FLOOR` (unset until E5-T10 fits it), `TURN_DEADLINE_S=60`, `VALKEY_URL`. `VALKEY_URL` is one SSM SecureString with user and password: `rediss://` in prod, `redis://localhost` in demo. Removed: `LLM_MONTHLY_HARD_STOP_USD` (replaced by the tenant budgets, [9.5](09-observability.md#95-spend-control)).

### 6.7 Connector contract (D10, D11)

Connector Protocol with exactly 2 implementations (HTTP fetch with a declared User-Agent and throttle; committed-file), [05.6](05-data-model-and-storage.md). Methods `list()` and `fetch()`; bytes land in S3 `bronze/` by sha256, then scan, `quarantine/` on failure, silver, chunk, embed, index (D11). The v2 `source_observations` two-strike withdrawal, change-signal tables and per-source license classes are not carried (05 "Not carried"). Source throttles: eCFR gzip required, SEC <= 10 req/s cap ([r5b A5](../../library/research/r5b/A5-datasets.md)).

### 6.8 `as_of` parameter and echo (D13)

`as_of` comes from a date parser, else the UI chip, else DB `current_date`; never from the model (12.2 stage 4). It is a hard filter on `valid_range` and part of the answer-cache key (D8). `meta` echoes the applied `as_of` (6.2).

### 6.9 Erasure and cell directory

Erasure is `erase_subject()` plus an `erasure_proof` row, no HTTP deletion API in v3 (ADR-047, [05-1](05-1-rls-indexes-versioning-and-deletion.md)). Cell directory: static signed JSON in the repo; `home_cell` mismatch returns 421 (D27, ADR-049); no runtime refresh, tenant move or `TENANT_MOVED`.
