> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 4. Components and responsibilities (v3, AWS)

Source: decision-v3 D1-D28 and [decision-v3.1](../../library/research/r5/decision-v3.1.md) D29-D40 (ADR-040 to ADR-057). The container diagram is [architecture-diagram.md](../architecture-diagram.md) section 2; the AI components and their interfaces are [12.1](12-ai-system.md#121-components-and-interfaces). The v2 text (Cloud Run services, Cloud Armor, Kong on Cloud Run, Valkey, `fa-worker` roles, Cloud Run jobs, Cloud SQL, GCS, BigQuery, Identity Platform, Model Armor, Confluent) is superseded by ADR-040 to ADR-049 and kept in git history; v3.2 brings Valkey back for three uses (4.13, ADR-058).

Arch v3.2 (ADR-058 to ADR-067) has two profiles from one codebase: `demo` (built, then destroyed) and `prod` (always on) (ADR-059). A fact with no profile named holds for both.

Runtime shape (ADR-068 to ADR-072): ECS Fargate ARM in both profiles. Two images: `fa-api` (entrypoints `api` and `worker`, and the jobs) and `fa-kong` ([15](15-images-and-rollback.md)). Request path: user -> CloudFront + WAF -> public ALB -> api -> internal ALB -> Kong -> OpenAI; SSE returns on the same path. No user request reaches Kong.
- **Prod:** three services, `api`, `worker` and `kong`, in 2 zones, each with its own task role, execution role, security group and deploy. Valkey is ElastiCache (4.13). Task sizes and scaling: [07 7.0](07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery).
- **Demo:** one task with `api`, `worker` and `valkey` (1 vCPU / 2 GB) and a `kong` service (1 x 0.5 vCPU / 1 GB) behind an internal ALB, so the demo tests the real Kong path. Public subnets with public IPs, no NAT. Fallback, only if the 25 min destroy cap fails in the first skeleton (ADR-075): a Kong sidecar in the one task and no internal ALB.
- **Jobs:** `ecs run-task` of `fa-api`. Ingest and eval-probe also run a Kong sidecar (4.7). In AWS there is no frontend task. Local dev is docker compose with the same images; the frontend runs there in its own nginx container ([17.13](17-frontend.md#1713-local-container-and-compose)). Compose has no ALB or WAF.

### 4.1 CloudFront and WAF (D22, ADR-041)
- HTTPS on `*.cloudfront.net`; SPA from S3 through OAC; `/v1/*` forwarded to the public ALB; The default behavior has a viewer-request function for deep links and the response headers policy ([17.3](17-frontend.md#173-routes-and-screens), [17.9](17-frontend.md#179-security-headers-csp-sanitizing)); there are no custom error responses; caching is off for `/v1/*`. WAF on CloudFront, flag `WAF_ENABLED` default on (demo: 1 ACL, 3 rules; cost in [02 2.5](02-quality-attributes.md)). Managed rule groups: [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22). The `/v1/*` policy forwards `Authorization`, `Idempotency-Key`, `Last-Event-ID` and `CloudFront-Viewer-Address`. Body-size rule, rate rule (prod; ADR-064) and SSE timing: [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22) rows 4, 5 and 7. Prod uses an own domain with an ACM certificate. CloudFront availability on the free plan and SSE read timeout are UNCONFIRMED (spike S-A1). Fallback (demo only): ALB HTTPS with an imported self-signed cert and the SPA served by api. That listener is in `core`, accepts `demo_allowed_cidrs` (empty by default) on 443 and has no secret-header rule.

### 4.2 ALB (D22)
- **Public ALB:** idle timeout in [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22) row 7 (default 60 s, max 4000 s; pings do not reset it, r5b-A2); the api keep-alive is 305 s. Demo: listener HTTP. Prod: HTTPS only, with an own domain and ACM certificate (no self-signed), across 2 zones (ADR-064). Both: locked by the CloudFront prefix list and a secret header (except the demo fallback of 4.1); the api security group accepts only the public ALB (D20). The target is the api; health check `/healthz`. Listener rules forward only the public paths. Both ALBs, their listeners, target groups and rules are in the `core` stack.
- **Internal ALB:** in front of the `kong` service, for model calls only (4.3). Idle timeout 120 s. Prod: HTTPS listener with a certificate for our domain; ALB to Kong is HTTP inside the VPC (ASSUMPTION: acceptable). Demo: HTTP :80, because the demo has no domain.
- Edge jobs, their owners and the security groups: [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22).

### 4.3 Kong (container `kong`, D22, R4, D29, D33, D34)
- `kong:3.9.5`, DB-less, OSS plugins plus one custom plugin. No JWT verification. It serves `/llm/*` only and is internal only (ADR-070, ADR-071).
- **Placement:** its own ECS service behind the internal ALB (4.2), in private subnets in prod. The api, the worker and the drills call it at `KONG_LLM_BASE_URL`. Ingest and eval-probe use a sidecar of the same image with their own OpenAI project key, so ingest cannot starve chat (ADR-067). Migrate makes no model call. No Service Connect and no Cloud Map.
- **Model egress (`/llm/*`, api, worker and jobs only):** exactly five routes: `/llm/answer`, `/llm/degrade`, `/llm/aux`, `/llm/offline` (local and the GitHub runner only, never inside AWS), `/llm/embeddings`. Each has `key-auth` (`hide_credentials: true`), `rate-limiting`, `ai-proxy`, `langfuse-tracer`. Each route has one model, because `ai-proxy` in 3.9 fixes one model per plugin. Embeddings use `route_type: preserve` (UNCONFIRMED; fallback: plain service with `request-transformer` that adds the key). Kong retries = 0 and SDK retries are off; retries ([12.4](12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057)), breaker, shed ladder, slots and budget stay in `llm_gateway` ([12](12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055), [09.5](09-observability.md#95-spend-control)). The `/llm/*` limit stays `local`, per replica, set high as a loop guard.
- **Image `fa-kong`:** Kong 3.9.5 + `kong/plugins/langfuse-tracer/` (`KONG_PLUGINS=bundled,langfuse-tracer`) + the `kong.yml` template; the entrypoint renders the optional `/llm/offline` route and the consumer key. The OpenAI key uses the Kong `env` vault reference and is held only by Kong. The chat, ingest and eval work each use their own OpenAI project and key, with a project limit (ADR-067).
- **`langfuse-tracer`:** one Langfuse generation per `/llm/*` call (route, model, tokens, cost, latency, time to first chunk, status, `prompt_version`, `request_id`, hashed tenant). It reads the api's `X-FA-*` headers and removes them before the call goes upstream, so OpenAI never gets them. Never prompt, passage or answer text. A Langfuse failure never delays or fails a model call ([09](09-observability.md)).
- **On failure:** with all Kong tasks down, no answer and no query embedding can be made. Every question then gets passages only (full-text search, `retrieval_degraded`; needs the OR-word search of E2-T7); exact answer-cache hits are still served. So Kong is on the 99.5% full-answer path, not on the 99.9% "answer or passages" path. No direct call to OpenAI bypasses Kong. Failure rows, replicas, scaling and drain: [07 7.0](07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery).
- **OSS risk:** act on a critical CVE with no fix for 30 days, or no OSS release for 12 months. Way out: another gateway behind the same `/llm/*` contract; `llm_gateway` and the `fa-kong` image change, and the tracer plugin is written again (inference).
- Routes, plugins, timeouts and health: [06 6.5](06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054). SSE no-buffer, unlicensed plugin load, `ai-proxy` behaviour and field pass-through are UNCONFIRMED: spike S-K1. Evidence: https://developer.konghq.com/plugins/ai-proxy/ . Kong does not use Valkey.

### 4.4 SPA (S3 + CloudFront)
- The frontend is its own system: static files on S3 behind CloudFront. Owner: [17](17-frontend.md). React 19 + TypeScript + Vite, with modules `app`, `features` and `shared`.
- It talks to the backend only through the contract in `docs/contracts` ([17.4](17-frontend.md#174-api-contract)).
- Cognito managed login with Authorization-code + PKCE; fetch-based SSE client with `Last-Event-ID` resume and `Idempotency-Key`; sentence-gated rendering of `delta` and `citation` events (L-UI lane, D26); renders sanitized markdown only (carried from v2). Replaces Next.js 14 (G-13). Tests: vitest, Playwright.

### 4.5 api modules (container `api`)
Single deployable, modular monolith; DB login role `fa_app` (D13). Module names follow 12.1. One api process per vCPU. No transaction is open and no connection is checked out during a model stream (a test asserts 0 while streaming). A turn has a hard deadline of 60 s (`TURN_DEADLINE_S`).
- **`edge`**: plain ASGI middleware, not `BaseHTTPMiddleware` (ADR-070). It does the api's part of the edge jobs ([08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)). Fuse values: [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22) row 5. The same code runs in compose, `kind`, demo and prod. The api drops an inbound `traceparent`.
- **`open_streams`**: each uvicorn process emits its count of open streams once a minute (CloudWatch EMF); it is a scaling signal (emitted in prod only; [07 7.0](07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery)).
- **`auth` / `principal`**: verify iss, aud, `token_use`, exp against cached JWKS (keep last good keys 1 h on fetch failure); read `custom:tenant_id`; load role, tier and jurisdictions from `users` (`custom:role` never authorizes); `home_cell` must equal `use1-a` else 421 (D21, D27).
- **`chat_pipeline`**: retrieve-first fixed workflow as async functions with per-stage timeouts, no tool loop on the default path; `AGENTIC_FOLLOWUP` (max 2 extra rounds) is a flagged exploratory arm (D1, 12.2).
- **`limits`**: after the token check, 6/min per user and a default of 120/min per tenant, counted in Valkey (4.13, ADR-064).
- **`guard_in` / `guard_out`**: size cap, Presidio (in a process pool, off the event loop), injection heuristics, spotlighted results, output verifiers (citation, numeric, as-of), PII-out scan (D6, 12.7).
- **`Retriever`**: hybrid SQL (HNSW + FTS, RRF k=60, parent text included) under RLS with `as_of` hard filter, then `gpt-6-luna` rerank of 15 candidates (`RERANK_CANDIDATES`) in one call (via `/llm/aux`), top 6, and confidence gate (D7, D12, D13, D36, ADR-060). No rerank score (timeout `RERANK_TIMEOUT_MS=1500`, 429 or bad scores) means passages only until `SIMILARITY_FLOOR` is set (ADR-061, [12.11](12-ai-system.md#1211-confidence-gate-d7)).
- **`llm_gateway`**: `LLMGateway.stream(GatewayRequest)`; calls Kong only and picks the `/llm/*` route from the role (answer, degrade, aux, offline, embeddings); embed and rerank clients send through its transport, so it writes their spend to `llm_ledger`; parses the streamed strict JSON answer and releases a sentence only after the verifiers pass; per-tenant budget reserve and settle ([09.5](09-observability.md#95-spend-control)), 100 slots per process (a memory guard only; 2 s queue), breaker per process (5 fails / 30 s; a 429 does not open it), shed ladder and tier degrade ([12](12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055)), stable prompt prefix for provider caching, spend ledger from `usage`, cassette record/replay (D2, D4, D9, D24, D29, D37).
- **`events`**: transactional outbox writer in the same transaction as the business write; ids and hashes only (D28, 06.4).
- **`client_events`**: `POST /v1/client-events`, browser errors and page speed, written as log lines only ([17.12](17-frontend.md#1712-frontend-errors-page-speed-link-to-backend-traces)). A test checks the import borders of the backend ([17.2](17-frontend.md#172-module-tree-and-import-rules)).
- **Answer cache** and **resume stream**: in Valkey (4.13).
- **Admin, escalation, quarantine endpoints**: TBD (not in decision-v3).

### 4.6 worker (container `worker`, D11, D18)
- Standing outbox relay: polls `outbox` with `FOR UPDATE SKIP LOCKED` and the `xmin` guard (D28); the `worker` is its own service in prod (a container in the one task in the demo); only one worker relays at a time (advisory lock); it also handles `cache.purge` (4.13), marks dead turns interrupted (a turn is dead when `turn_events` seq 0 is older than 5 min and its `data.status` is still `running`; the api sets `done` or `failed` when it saves the message, the worker sets `interrupted`; the money side is in [09.5](09-observability.md#95-spend-control)), emits `llm_spend_mtd_usd` every 60 s, runs the daily retention job under an advisory lock (prod, [14](14-delivery-workflows.md)), and writes batches to `events/` today; a Kafka producer would replace the sink later (ADR-046). It does not claim `ingest_jobs`: the `ecs run-task` ingest (`index.yml`) embeds and indexes and writes `ingest_jobs` and `outbox` rows (D11). DB role `fa_worker`. No Kafka consumer roles, `acl-applier`, `erasure-worker`, `bq-sink` or `eval-judge` consumers in v3 ([05](05-data-model-and-storage.md) "Not carried"); online sampled judging reads outbox rows ([13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation)). The `worker` makes no model call for ingest or relay. Its only model call is the sampled online judge: it uses the `llm_gateway` code and calls the `kong` service with `KONG_LLM_BASE_URL` and `KONG_LLM_API_KEY`, never a provider key.

### 4.7 `ecs run-task` jobs (api image, D18)
| Job | DB role | Purpose |
|---|---|---|
| `migrate` | `fa_owner` | Alembic schema, roles, RLS, pgvector extension; asserts role flags (`_migrate-seed.yml`) |
| `seed` | `fa_owner` | 3 synthetic firms, 9 Cognito users, honeytokens (D10) |
| `ingest` | `fa_worker` | Flow 2 of [04-1](04-1-key-flows.md), then `dbt run` |
| `eval-probe` | `fa_eval` | Eval harness against the live env (`env` target, D17) |
| `reindex-drill`, `erasure-drill` | `fa_worker` | Embedding generation flip and rollback; ledger, purge, Parquet probe, proof row (D12, D13, D14) |

The `ingest` sidecar holds the ingest OpenAI project key, and evals use the eval project key (ADR-067). An ingest job has a lease and at most 3 attempts. Run large ingests off-hours. `ingest` and `eval-probe` task definitions have two containers: `kong` (sidecar, `essential=false`) and the job (`essential=true`, `dependsOn` kong HEALTHY); the task ends when the job ends. `migrate` and drills need no sidecar; drills call the `kong` service. The `eval-probe` sidecar serves only retrieval, rerank and answer calls, with `KONG_OFFLINE_ROUTE_ENABLED=false`; judge calls go through the GitHub runner's Kong ([14.5a](14-delivery-workflows.md)).

The job task definitions are in the `jobs` stack. In prod, `ops-prod` starts `tenant-create`, `user-create`, `ingest`, `index-flip` and `restore` ([14.5](14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052)).

Workflow-level contracts: [14.5a](14-delivery-workflows.md). v2 jobs (`maintenance`, `etl-public`, `purge-source`, `reconcile`, `erasure-verify`, `move-tenant`, `redteam`, `demo-prewarm`, `demo-ttl`) are not carried; TTL is the reaper of D25. Retention and erasure replay in v3: [14.8.2](14-delivery-workflows.md#1482-recovery-and-restore-drill-d48).

### 4.8 RDS PostgreSQL 17 (D19)
- Both profiles: PostgreSQL 17, private subnets, SG from the api, worker and job security groups only, pgvector 0.8.1, no RDS Proxy (session settings pin connections). One store for relational data, vectors (HNSW), full text, conversation turns, outbox, budgets and ledgers ([05](05-data-model-and-storage.md)). The answer cache is in Valkey (4.13).
- Demo: `db.t4g.micro`, single-AZ, async pool 5, `backup_retention_period=0`, no log exports, no enhanced monitoring. 1 GB RAM: re-size trigger before 100k chunks (05).
- Prod (ADR-065): Multi-AZ, pool 10 per process, 14 days of backups with point-in-time restore, deletion protection, final snapshot, storage autoscaling on. Size per load step (ESTIMATE): L1 `db.t4g.medium` 50 GB, L2 `db.m7g.large` 100 GB, L3 `db.m7g.xlarge` 400 GB. Trigger for more connections work: over 60% of the maximum outside a deploy.

### 4.9 S3 (D11, D12, D24)
- `bronze/` (immutable, sha256), `silver/`, `quarantine/` and the other prefixes of the one env data bucket ([05](05-data-model-and-storage.md)), SPA bucket (the hashed assets of all releases, `index.html`, `config.json`; [17.10](17-frontend.md#1710-configjson-build-once-cache-rules)); bootstrap bucket holds Terraform state, evals, spend ledger, embedding cache and bronze cache. Versioned, encrypted.

### 4.10 Athena, Glue, dbt-athena (D14)
- Gold `corpus_stats`, `eval_results`, `llm_usage`; scan cap 1 GB per workgroup; dbt tests as contracts (ADR-046). Not a request-path dependency.

### 4.11 Platform services and deployment view
Deployment diagram: [architecture-diagram.md](../architecture-diagram.md) section 5. Terraform owns every AWS resource (bootstrap persists; demo env created and destroyed, D25; prod is a separate account with no destroy tools, ADR-059, [14.4](14-delivery-workflows.md#144-environments-and-iac)). GitHub Actions reach AWS by OIDC: the demo account has `plan-ro`, `env-admin` and `eval-rw`; the prod account has `plan-ro` and `prod-deploy`. The drift plan uses `plan-ro`. The `api` and `worker` task roles can write to X-Ray ([08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)). Secrets: SSM SecureString injected by ECS `secrets` (D23); the OpenAI key goes to Kong containers only (service and job sidecars), and `api`, `worker` and jobs hold only the Kong consumer key (D33). Images: `fa-api` and `fa-kong` in ECR, arm64, built once, tagged `sha-<git>` and deployed by digest ([15](15-images-and-rollback.md)). Prod network: public ALB and one NAT gateway per zone in public subnets; services, jobs and the internal ALB in private app subnets; RDS and Valkey in private data subnets. Everything is code ([16](16-everything-as-code.md)). Cognito: one pool (D21). CloudWatch, X-Ray, Langfuse: [09](09-observability.md).

### 4.12 SaaS dependencies
- **OpenAI** (only external model processor, reached through Kong): `gpt-6.1-terra` answer, `gpt-6-luna` degrade, rerank, history summary and A3 contextual prefix, `gpt-6.2-sol` offline, `text-embedding-3-small` with `dimensions=1024`; chat models run with `reasoning_effort=none` except offline (D30, D31, D35, D36). A prepaid balance is needed. Evidence: https://platform.openai.com/docs/models , https://platform.openai.com/docs/pricing .
- **Langfuse Cloud**: traces, generations, scores. Demo: Hobby, 50k units/month, 30-day retention, client-side unit counter (D24). Prod: Core with sampling ([09](09-observability.md#93-langfuse-hobby-and-unit-budget), ADR-066). Plugin generations count toward the unit cap; the api SDK emits no generation spans (D34).
- **Public sources**: S1-S5 reached only by the connectors ([03](03-system-context-and-boundaries.md)).

### 4.13 Valkey (container `valkey` in demo, ElastiCache in prod; D41, ADR-058)

"Redis" in the arch means this Valkey (20% cheaper per node than Redis OSS, same commands). It is never the only copy of data that must not be lost. Kong does not use it. Not serverless (no choice of eviction).

| Form | Demo | Prod |
|---|---|---|
| Engine | Valkey 8 container, in compose and in the demo task with `api` and `worker` | ElastiCache for Valkey, node-based, cluster mode off |
| Copies | 1, no disk | primary + replica in 2 zones, automatic failover in seconds |
| Security | localhost only | TLS required, encryption at rest, RBAC user; private subnets; only the api, worker and job security groups |
| Eviction | `volatile-lru` | `volatile-lru` (default); every key has a TTL |
| Size | `maxmemory 128mb` | t4g micro / small / medium at L1 / L2 / L3; need 41 / 408 / 2,040 MB, usable 0.40 / 1.10 / 2.49 GB after the 25% reserve (ESTIMATE) |
| Cost a month | $0 | $18.69 / $37.38 / $75.92 (ESTIMATE) |

**Exactly three uses** (one group; losing any key is harmless):

| Use | Key | TTL | Tenant isolation | If evicted | When Valkey is down |
|---|---|---|---|---|---|
| Answer cache | `fa:ac:{tenant_id}:{sha256}`, hash fields as in [12.6](12-ai-system.md#126-caching-d4-d8-adr-048) | 24 h | Tenant from the verified token. Every hit re-reads the cited passages under RLS and re-runs the verifiers | miss | miss: full price, correct answer |
| Request limits | `fa:rl:{tenant_id}:{user_id}:{minute}`, `fa:rl:{tenant_id}:{minute}`, `fa:rl:ce:{tenant_id}:{user_id}:{minute}` (client events); INCR + EXPIRE | 2 min | Internal uuids from the token | one window restarts | allow (fail open) and alarm. WAF, slots and the Postgres budget still hold |
| SSE resume stream | `fa:turn:{tenant_id}:{turn_id}`; XADD, XREAD; entry id `{seq}-0` = `Last-Event-ID` | 10 min | First read the turn row in Postgres under RLS, then Valkey | falls back to Postgres | the live stream goes on; resume replays the saved message, or returns a retryable error |

- Keys hold only uuids, a hash and a minute. Never a question, name, email, IP or token. The stream gets an event only after the verifiers released it.
- Client timeout 50 ms, except the blocking XREAD (15 s, longer than the heartbeat). A Valkey error never fails a turn. `/readyz` does not check Valkey.
- The producer adds a heartbeat entry (`{seq}-{n}`) every 10 s; the reader does not send it on. No entry for 30 s means the producer died: the reader first looks for the saved message in Postgres and replays it. Only if there is none, it sends `UPSTREAM_INTERRUPTED`, retryable, and the client retries with a new `Idempotency-Key`.
- The reader requires consecutive `seq`. On a gap (failover or eviction) it stops reading and replays the saved message, or returns the retryable error. It never sends `done` after a gap.
- One-minute windows allow up to 2x at a window edge. Accepted; the budget limits money.
- **Erasure purge (same code in both profiles):** a run-task cannot reach a container in another task (demo), so erasure writes a `cache.purge` row to the outbox. The worker deletes `fa:ac:{tenant}:*` and `fa:turn:{tenant}:*` by SCAN (all tenants for a public document). It deletes at once and again when the row is 2 min old, to catch turns that were running; when it sets `published_at`: [5.15](05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047). After a crash or a Valkey error the row is still open, so the delete runs again. The row has its own aggregate, so it does not delay other events.
- **Revisit triggers:** live streams evicted (memory over 100% of usable, about 60 QPS, ESTIMATE): first step `m7g.large`, +$108.62 a month. A single-flight lock when more than 5% of turns duplicate one still running. A token bucket here only if 429s stay over 1% of calls for 15 min although shedding works.
