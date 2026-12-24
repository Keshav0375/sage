> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 6. Interfaces and contracts (v3, AWS)

Source: decision-v3 D3, D5, D11, D21, D22, D27, D28, R4; tables in [05](05-data-model-and-storage.md); config keys in [12.10](12-ai-system.md) and [13.8](13-evaluation-and-llmops.md). Route shapes marked "carried from v2" are the v2 HTTP shape with the GCP parts replaced (git history has the full v2 text); anything v2 had that decision-v3 does not mention is TBD (not in decision-v3). The v2 Kafka topic catalogue, Identity Platform tenant discovery, Model Armor, `X-Serverless-Authorization`, Valkey rate limits, deletion-request API, acl-change API, tools catalogue and `cells.json` runtime are superseded (ADR-040 to ADR-049).

### 6.1 HTTP API v1 (served by `api` behind Kong; same origin as the SPA through CloudFront)

All `/v1` routes require `Authorization: Bearer <Cognito ID token>` (D21). The api verifies iss, aud, `token_use`, exp against cached JWKS and takes `custom:tenant_id` from the token; the role comes from `users`, and `custom:role` never authorizes; Kong does not verify JWTs (D21, D22). Errors are JSON `{"error": {"code", "message", "request_id", "retryable"}}` with a stable code and a fixed message, never exception text. `X-Request-Id` is set by Kong (`correlation-id`) and returned.

| Method and path | Role | Request | Response |
|---|---|---|---|
| `GET /v1/me` | any | none | `{user_id, tenant_id, display_name, role, tier, jurisdictions}` (carried from v2; `licenses` TBD) |
| `POST /v1/chat` | any | header `Idempotency-Key` (required); body `{conversation_id?, message, as_of?}` | `text/event-stream` (6.2); 409 `IDEMPOTENCY_KEY_REUSED` on a different body (insert `turn_events` seq 0 `ON CONFLICT DO NOTHING`, 12.2 stage 3) |
| `GET /v1/chat/{turn_id}/events` | owner | header `Last-Event-ID` | replay of `turn_events` with `seq > Last-Event-ID`, then tail until `done` |
| `GET /v1/conversations`, `GET /v1/conversations/{id}`, `GET /v1/conversations/{id}/messages`, `DELETE /v1/conversations/{id}` | owner | `?cursor` | own conversations, messages with redacted citations; delete = 204 (carried from v2) |
| `POST /v1/messages/{id}/feedback` | owner | `{score: -1 or 1, comment?}` | 204 (carried from v2) |
| `GET /healthz` | none | none | liveness; ALB health check (09.6) |
| `GET /readyz` | none | none | DB reachable, role flags and FORCE RLS asserted, pgvector >= 0.8, Voyage and Anthropic keys present, verifier initialised, JWKS loaded (09.6) |

Admin, escalation and quarantine routes: TBD (not in decision-v3). Tenant discovery by URL slug is not needed: Cognito has one pool and the tenant comes from the token claim (D21).
Error codes (from 12.2 and 12.12): `UNAUTHENTICATED` 401, `FORBIDDEN` 403, `INPUT_TOO_LONG` 413, `RATE_LIMITED` 429 with Retry-After (Kong), `BUSY` 429 (queue full), `GUARD_ERROR` (Presidio failed, fail closed), `UNAVAILABLE` 503, `WRONG_CELL` 421 (D27), SSE `error UPSTREAM_INTERRUPTED` (Anthropic fails after the first token, 12.2).

### 6.2 SSE event contract (D5)

`Content-Type: text/event-stream`. Each event has `id: <seq>` (strictly increasing within a turn, persisted in `turn_events`), `event: <name>` and a JSON `data:`; the client reconnects with `Last-Event-ID` to the replay route. Events (D5):

| Event | Notes |
|---|---|
| `meta` | turn id, `as_of` applied, `retrieval_degraded` flag |
| `status` | stage progress (retrieving, reranking, answering) |
| `delta` | output text, released sentence by sentence after the verifiers pass |
| `citation` | emitted from `citations_delta` after the sentence verifies; chunk id and range |
| `refusal` | `NO_FIRM_DOCUMENTATION` (gate failed, $0 LLM) or `UNVERIFIED`/policy refusals; escalate offer |
| `degraded` | a lower model tier or retrieval-only mode is serving |
| `error` | code and `retryable`; stream ends |
| `done` | last event, `finish_reason` |

`: ping` comment every 15 s while waiting; ALB idle timeout 300 s; Kong no-buffer; retry only before the first token (D5). Payload field names for `citation` depend on spike S-C1 (UNCONFIRMED, [12.4](12-ai-system.md)). The v2 `tool`, `notice`, `footer` and `turn` events are not in D5: TBD (not in decision-v3). If the instance producing a turn dies, the replay route appends `error {UPSTREAM_INTERRUPTED, retryable: true}` after `TURN_LEASE_S` (value TBD).

### 6.3 Model-facing contract (D1, D3)

No tool loop on the default path: retrieval is run first by the workflow and its results are passed as `search_result` blocks (native Citations); retrieved text is untrusted and spotlighted (D3, D6, [12.4](12-ai-system.md)). Tools exist only in the flagged exploratory `AGENTIC_FOLLOWUP` arm (max 2 extra rounds, default off, D1); their definitions: TBD (not in decision-v3). Tools never accept `tenant_id`, tier or jurisdiction; those come from the principal (RLS, D13).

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

### 6.5 Kong routes and plugins (OSS 3.9.5, DB-less, edge only; D22, R4)

Chain: CloudFront -> ALB -> Kong -> api on localhost (D18, D22). OSS plugins only: `rate-limiting` (6 req/min/user per proposal B stage 1; key without Valkey: TBD, local policy per task), `request-size-limiting` (16 KB), `correlation-id`, `request-transformer` (strip client identity headers). No `ai-*`, no Enterprise plugins, no JWT verification, never a route to `/v1/messages` (R4, r5b-A4). SSE chat routes: response and request buffering off. Which OSS plugins load unlicensed and SSE no-buffer behaviour are spike S-K1 (D26). Gateway audit goes to CloudWatch Logs and S3 (ADR-041); the field whitelist (no `Authorization`, no bodies, no query strings) is carried from v2. `kong.yml` is in git, built into the arm64 image (D18, 14.1) and validated in CI with `kong config parse` (carried from v2). Kong returns 404 for any path not listed.

| Route | Paths / methods | Upstream | Plugins |
|---|---|---|---|
| `chat` | `POST /v1/chat` | api | transformer, strict rate limit, size limit, corr-id, no-buffer |
| `chat-resume` | `GET /v1/chat/{id}/events` | api | as `chat` |
| `api` | prefix `/v1/` | api | transformer, general rate limit, size limit, corr-id |

### 6.6 Configuration keys

Names and defaults are owned by the component files: AI gateway, cache, SSE, retrieval and cost keys in [12.10](12-ai-system.md); eval keys in [13.8](13-evaluation-and-llmops.md); observability keys in [09](09-observability.md). Secrets (Anthropic, Voyage, Langfuse keys, DB password) come from SSM SecureString through ECS `secrets` (D23). No secret defaults in code: missing config fails boot (carried from v2).

### 6.7 Connector contract (D10, D11)

Connector Protocol with exactly 2 implementations (HTTP fetch with a declared User-Agent and throttle; committed-file), [05.6](05-data-model-and-storage.md). Methods `list()` and `fetch()`; bytes land in S3 `bronze/` by sha256, then scan, `quarantine/` on failure, silver, chunk, embed, index (D11). The v2 `source_observations` two-strike withdrawal, change-signal tables and per-source license classes are not carried (05 "Not carried"). Source throttles: eCFR gzip required, SEC <= 10 req/s cap ([r5b A5](../../library/research/r5b/A5-datasets.md)).

### 6.8 `as_of` parameter and echo (D13)

`as_of` comes from a date parser, else the UI chip, else DB `current_date`; never from the model (12.2 stage 4). It is a hard filter on `valid_range` and part of the answer-cache key (D8). `meta` echoes the applied `as_of` (6.2).

### 6.9 Erasure and cell directory

Erasure is `erase_subject()` plus an `erasure_proof` row, no HTTP deletion API in v3 (ADR-047, [05-1](05-1-rls-indexes-versioning-and-deletion.md)). Cell directory: static signed JSON in the repo; `home_cell` mismatch returns 421 (D27, ADR-049); no runtime refresh, tenant move or `TENANT_MOVED`.
