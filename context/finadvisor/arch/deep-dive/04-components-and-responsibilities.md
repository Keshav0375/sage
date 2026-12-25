> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 4. Components and responsibilities (v3, AWS)

Source: decision-v3 D1-D28 and [decision-v3.1](../../library/research/r5/decision-v3.1.md) D29-D39 (ADR-040 to ADR-057). The container diagram is [architecture-diagram.md](../architecture-diagram.md) section 2; the AI components and their interfaces are [12.1](12-ai-system.md#121-components-and-interfaces). The v2 text (Cloud Run services, Cloud Armor, Kong on Cloud Run, Valkey, `fa-worker` roles, Cloud Run jobs, Cloud SQL, GCS, BigQuery, Identity Platform, Model Armor, Confluent) is superseded by ADR-040 to ADR-049 and kept in git history.

Runtime shape (D18, ADR-040): one Python image with entrypoints `api` and `worker`; ONE ECS service `app` runs one Fargate ARM task (1 vCPU / 2 GB) with three containers on localhost: `kong`, `api`, `worker`. Ingest, migrate, eval-probe and drills are `ecs run-task` of the api image; the ingest and eval-probe tasks also run a Kong sidecar, because they call models (D33). No separate frontend task. Local dev is docker compose with the same image; Kong there can reach Ollama on the developer Mac (D32).

### 4.1 CloudFront and WAF (D22, ADR-041)
- HTTPS on `*.cloudfront.net`; SPA from S3 through OAC; `/v1/*` forwarded to the ALB; WAF on CloudFront, flag `WAF_ENABLED` default on (1 ACL, 2 rules, ~$1.8 per 160 h). CloudFront availability on the free plan and SSE read timeout are UNCONFIRMED (spike S-A1). Fallback: ALB HTTPS with an imported self-signed cert and the SPA served by api.

### 4.2 ALB (D22)
- Idle timeout 300 s (default 60 s, max 4000 s; pings do not reset it, r5b-A2). Listener HTTP, locked by the CloudFront prefix list and a secret header; the task SG accepts only the ALB SG (D20). Health check `/healthz`. Listener rules forward only the public paths, never `/llm/*` (D33).

### 4.3 Kong (container `kong`, D22, R4, D29, D33, D34)
- `kong:3.9.5`, DB-less, one container, OSS plugins plus one custom plugin. No JWT verification. It serves two route sets.
- **Edge (`/v1/*`, user traffic):** strip client identity headers, rate limit, request size limit (16 KB), correlation id, no-buffer SSE. `GET /healthz` and `GET /readyz` also go to the api. Kong also strips `X-FA-*` from inbound `/v1/*` traffic, so a browser cannot forge them. The 16 KB limit and `request-transformer` apply to `/v1/*` only.
- **Model egress (`/llm/*`, api, worker and jobs only):** exactly six routes: `/llm/answer`, `/llm/degrade`, `/llm/aux`, `/llm/offline` (local and the GitHub runner only, never inside AWS), `/llm/local` (only when `OLLAMA_ENABLED=true`, no provider key), `/llm/embeddings`. Each has `key-auth` (`hide_credentials: true`), `ip-restriction`, `rate-limiting`, `ai-proxy`, `langfuse-tracer`. Each route has one model, because `ai-proxy` in 3.9 fixes one model per plugin. Embeddings use `route_type: preserve` (UNCONFIRMED; fallback: plain service with `request-transformer` that adds the key). Kong retries = 0; retry, breaker, degrade, concurrency and the $25 stop stay in `llm_gateway`.
- **Image:** Kong 3.9.5 + `kong/plugins/langfuse-tracer/` (`KONG_PLUGINS=bundled,langfuse-tracer`) + the `kong.yml` template; the entrypoint renders the two optional routes and the consumer key. The OpenAI key uses the Kong `env` vault reference and is held only by Kong.
- **`langfuse-tracer`:** one Langfuse generation per `/llm/*` call (route, model, tokens, cost, latency, time to first chunk, status, `prompt_version`, `request_id`, hashed tenant). It reads the api's `X-FA-*` headers and removes them before the call goes upstream, so OpenAI never gets them. Never prompt, passage or answer text. A Langfuse failure never delays or fails a model call ([09](09-observability.md)).
- Routes and plugins: [06.5](06-interfaces-and-contracts.md). SSE no-buffer, unlicensed plugin load, `ai-proxy` behaviour and field pass-through are UNCONFIRMED: spike S-K1. Evidence: https://developer.konghq.com/plugins/ai-proxy/ . Rate-limit counter store without Valkey: TBD (not in decision-v3).

### 4.4 SPA (S3 + CloudFront)
- Vite + React 19 + TypeScript. Cognito managed login with Authorization-code + PKCE; fetch-based SSE client with `Last-Event-ID` resume and `Idempotency-Key`; sentence-gated rendering of `delta` and `citation` events (L-UI lane, D26); renders sanitized markdown only (carried from v2). Replaces Next.js 14 (G-13). Tests: vitest, Playwright.

### 4.5 api modules (container `api`)
Single deployable, modular monolith; DB login role `fa_app` (D13). Module names follow 12.1.
- **`auth` / `principal`**: verify iss, aud, `token_use`, exp against cached JWKS (keep last good keys 1 h on fetch failure); read `custom:tenant_id`; load role, tier and jurisdictions from `users` (`custom:role` never authorizes); `home_cell` must equal `use1-a` else 421 (D21, D27).
- **`chat_pipeline`**: retrieve-first fixed workflow as async functions with per-stage timeouts, no tool loop on the default path; `AGENTIC_FOLLOWUP` (max 2 extra rounds) is a flagged exploratory arm (D1, 12.2).
- **`guard_in` / `guard_out`**: size cap, Presidio, injection heuristics, spotlighted results, output verifiers (citation, numeric, as-of), PII-out scan (D6, 12.7).
- **`Retriever`**: hybrid SQL (HNSW + FTS, RRF k=60, parent text included) under RLS with `as_of` hard filter, then `gpt-6-luna` rerank of the 30 candidates in one call (via `/llm/aux`), top 6, and confidence gate (D7, D12, D13, D36). Rerank timeout (700 ms), 429 or bad scores keep the RRF order.
- **`llm_gateway`**: `LLMGateway.stream(GatewayRequest)`; calls Kong only and picks the `/llm/*` route from the role (answer, degrade, aux, offline, local, embeddings); embed and rerank clients send through its transport, so it writes their spend to `llm_ledger`; parses the streamed strict JSON answer and releases a sentence only after the verifiers pass; budget guard ($25 hard stop), concurrency slot (8 in flight, 2 s queue), breaker (5 fails / 30 s), tier degrade, stable prompt prefix for provider caching, spend ledger from `usage`, cassette record/replay (D2, D4, D9, D24, D29, D37).
- **`events`**: transactional outbox writer in the same transaction as the business write; ids and hashes only (D28, 06.4).
- **Admin, escalation, quarantine endpoints**: TBD (not in decision-v3).

### 4.6 worker (container `worker`, D11, D18)
- Standing outbox relay: polls `outbox` with `FOR UPDATE SKIP LOCKED` and the `xmin` guard (D28); writes batches to `events/` today; a Kafka producer would replace the sink later (ADR-046). It does not claim `ingest_jobs`: the `ecs run-task` ingest (`50-ingest-index`) embeds and indexes and writes `ingest_jobs` and `outbox` rows (D11). DB role `fa_worker`. No Kafka consumer roles, `acl-applier`, `erasure-worker`, `bq-sink` or `eval-judge` consumers in v3 ([05](05-data-model-and-storage.md) "Not carried"); online sampled judging reads outbox rows ([13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation)). The `worker` makes no model call for ingest or relay. Its only model call is the sampled online judge: it uses the `llm_gateway` code over localhost Kong with `KONG_LLM_BASE_URL` and `KONG_LLM_API_KEY`, never a provider key.

### 4.7 `ecs run-task` jobs (api image, D18)
| Job | DB role | Purpose |
|---|---|---|
| `migrate` | `fa_owner` | Alembic schema, roles, RLS, pgvector extension; asserts role flags (40-migrate-seed) |
| `seed` | `fa_owner` | 3 synthetic firms, 9 Cognito users, honeytokens (D10) |
| `ingest` | `fa_worker` | Flow 2 of [04-1](04-1-key-flows.md), then `dbt run` |
| `eval-probe` | `fa_eval` | Eval harness against the live env (`env` target, D17) |
| `reindex-drill`, `erasure-drill` | `fa_worker` | Embedding generation flip and rollback; ledger, purge, Parquet probe, proof row (D12, D13, D14) |

`ingest` and `eval-probe` task definitions have two containers: `kong` (sidecar, `essential=false`) and the job (`essential=true`, `dependsOn` kong HEALTHY); the task ends when the job ends. `migrate` and drills need no sidecar. The `eval-probe` sidecar serves only retrieval, rerank and answer calls, with `KONG_OFFLINE_ROUTE_ENABLED=false`; judge calls go through the GitHub runner's Kong ([14.5a](14-delivery-workflows.md)).

Workflow-level contracts: [14.5a](14-delivery-workflows.md). v2 jobs (`maintenance`, `etl-public`, `purge-source`, `reconcile`, `erasure-replay`, `erasure-verify`, `move-tenant`, `redteam`, `demo-prewarm`, `demo-ttl`) are not carried; TTL is the reaper of D25.

### 4.8 RDS PostgreSQL 17 (D19)
- `db.t4g.micro`, single-AZ, private subnets, SG from the task SG only, pgvector 0.8.1, async pool 5, no RDS Proxy, `backup_retention_period=0`, no log exports, no enhanced monitoring. One store for relational data, vectors (HNSW), full text, conversation state, outbox, answer cache, ledgers ([05](05-data-model-and-storage.md)). 1 GB RAM: re-size trigger before 100k chunks (05).

### 4.9 S3 (D11, D12, D24)
- `bronze/` (immutable, sha256), `silver/`, `quarantine/`, SPA bucket, env buckets; bootstrap bucket holds Terraform state, evals, spend ledger, embedding cache and bronze cache. Versioned, encrypted.

### 4.10 Athena, Glue, dbt-athena (D14)
- Gold `corpus_stats`, `eval_results`, `llm_usage`; scan cap 1 GB per workgroup; dbt tests as contracts (ADR-046). Not a request-path dependency.

### 4.11 Platform services and deployment view
Deployment diagram: [architecture-diagram.md](../architecture-diagram.md) section 5. Terraform owns every AWS resource (bootstrap persists; env created and destroyed, D25). GitHub Actions reach AWS by OIDC with three roles (plan-ro, env-admin, eval-rw). Secrets: SSM SecureString injected by ECS `secrets` (D23); the OpenAI key goes to the `kong` container only, and `api`, `worker` and jobs hold only the Kong consumer key (D33). Images: ECR, arm64, tagged by git sha (D25). Cognito: one pool (D21). CloudWatch, X-Ray, Langfuse: [09](09-observability.md).

### 4.12 SaaS dependencies
- **OpenAI** (only external model processor, reached through Kong): `gpt-6.1-terra` answer, `gpt-6-luna` degrade, rerank, history summary and A3 contextual prefix, `gpt-6.2-sol` offline, `text-embedding-3-small` with `dimensions=1024`; chat models run with `reasoning_effort=none` except offline (D30, D31, D35, D36). A prepaid balance is needed. Evidence: https://platform.openai.com/docs/models , https://platform.openai.com/docs/pricing .
- **Ollama** (local development and an exploratory eval arm; not in AWS, not a production fallback): tag from `OLLAMA_MODEL` (example `qwen3:8b`), https://docs.ollama.com/api/openai-compatibility (D32).
- **Langfuse Cloud Hobby**: traces, generations, scores; 50k units/month, 30-day retention; client-side unit counter (D24). Plugin generations count toward the unit cap; the api SDK emits no generation spans (D34).
- **Public sources**: S1-S5 reached only by the connectors ([03](03-system-context-and-boundaries.md)).
