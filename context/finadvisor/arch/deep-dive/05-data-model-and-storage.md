> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 5. Data model and storage (v3, AWS)

Rewrite of the v2 (GCP) data model for ADR-040, 046, 047, 048, 049 (decisions D10-D14, D19, D27, D28), amended by D29-D39 of [decision-v3.1](../../library/research/r5/decision-v3.1.md) (ADR-054 to ADR-057). v2 text is in git history and in `decision-logs.md`; GCP services appear here only as superseded history. Policies, vector index, versioning and erasure are in [05-1](05-1-rls-indexes-versioning-and-deletion.md). Related: [AI system](12-ai-system.md), [evaluation](13-evaluation-and-llmops.md), [observability](09-observability.md).

### 5.1 Stores

| Store | Choice (decision) | Holds | Config that matters |
|---|---|---|---|
| OLTP + vector + FTS | RDS PostgreSQL 17 `db.t4g.micro` single-AZ, pgvector 0.8.1 (D19) | all tables of 5.3, `chunks` with HNSW and `tsv` | private subnets, SG from the task SG only; async pool 5 per task; no RDS Proxy; `backup_retention_period=0`; no log exports; no enhanced monitoring; Alembic via `ecs run-task` |
| Object store (env) | S3, versioned, encrypted (D11) | `bronze/{sha256}` immutable raw; `silver/` sectioned Parquet; `quarantine/`; `events/` outbox batches; `gold/` Parquet | S3 gateway endpoint (free); env-down pre-deletes versions and delete markers |
| Object store (bootstrap, survives destroy) | S3 persist bucket (D12, D24) | embedding cache `sha256(chunk)+model+dim`, bronze cache, golden set and labels, eval reports, spend-ledger export, Terraform state | cost < $1/month |
| Warehouse | Athena + Glue Data Catalog + dbt-athena over plain Parquet (D14) | gold `corpus_stats`, `eval_results`, `llm_usage` | workgroup scan cap 1 GB; no idle cost; 10 MB minimum per query (UNCONFIRMED, spike S-D1) |
| Answer cache | Postgres table (D8) | exact-key answers | TTL 24 h; see [12.6](12-ai-system.md#126-caching-d4-d8-adr-048) |
| Secrets | SSM Parameter Store SecureString (D23) | OpenAI key (injected into the `kong` container only), Kong consumer key, Langfuse keys, DB password | injected by ECS `secrets` |

No ElastiCache/Valkey, no DynamoDB, no Redshift, no Aurora (express only on the free plan), no Kafka runtime (only the D28 contract, 5.6). Superseded v2 stores: Cloud SQL (Postgres 16), GCS, BigQuery, Confluent Kafka, Valkey, Dagster, Secret Manager.

### 5.2 Entity-relationship diagram

```mermaid
erDiagram
    tenants ||--o{ users : "tenant_id"
    tenants ||--o{ documents : "tenant_id"
    documents ||--o{ document_versions : "(tenant_id, doc_id)"
    document_versions ||--o{ chunks : "(tenant_id, version_first_id)"
    embedding_generations ||--o{ chunks : "embed_gen"
    users ||--o{ conversations : "(tenant_id, user_id)"
    conversations ||--o{ messages : "(tenant_id, conversation_id)"
    messages ||--o{ turn_events : "turn_id"
    tenants ||--o{ answer_cache : "tenant_id"
    tenants ||--o{ ingest_jobs : "tenant_id"
    tenants ||--o{ outbox : "tenant_id"
    tenants ||--o{ erasure_ledger : "tenant_id"
    erasure_ledger ||--o| erasure_proof : "request_id"
    documents ||--o{ quarantine_items : "(tenant_id, document_id)"
    tenants {
        uuid id PK
        text slug UK
        text kind "firm, public or eval"
        text home_cell "use1-a"
        bigint corpus_epoch
        bigint acl_version
        smallint active_embed_gen
        boolean llm_egress_ack
    }
    chunks {
        uuid tenant_id PK
        uuid id PK
        uuid document_id FK
        text kind "child or parent"
        text section_path
        text content
        daterange valid_range
        tstzrange system_range
        halfvec1024 embedding
        tsvector tsv
        smallint tier_required
        text jurisdiction
        smallint embed_gen
    }
```

### 5.3 Tables

All tenant tables: first key column `tenant_id uuid NOT NULL`; composite FKs start with `tenant_id` (FK checks bypass RLS, so a single-column FK would let a tenant probe other tenants' ids). Ids are UUIDv7 or ULID with the `cell_id` prefix where cell-ready (D27). Times `timestamptz`. `ENABLE` + `FORCE ROW LEVEL SECURITY` on every table ([05-1](05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security)).

| Table | Key | Columns beyond key; rules |
|---|---|---|
| `tenants` | `id` | `slug` unique, `kind` (`firm`,`public`,`eval`), `home_cell` (`use1-a`), `corpus_epoch` (bumped last in a publish tx; part of cache key), `acl_version`, `active_embed_gen`, `llm_egress_ack` (boolean, default false; set true once the tenant acknowledges that prompt, passage, rerank and embedding text leaves AWS to OpenAI, D38); the `public` row holds public docs readable by all (D10) |
| `users` | `(tenant_id, id)` | `idp_sub` (Cognito `sub`, unique per tenant), `role` (`advisor`,`compliance`,`admin`), `tier smallint CHECK 1..3`, `jurisdictions text[]` subset of (`US`,`EU`,`UK`); mirrored from Cognito `custom:tenant_id` / `custom:role` at seed (D21); admin-created only |
| `documents` | `(tenant_id, id)` | `doc_key` (`source_id:external_id`, unique per tenant), `source_id`, `title`, `doc_type`, `jurisdiction`, `tier_required CHECK 1..3`, `licence_class`, `source_class`, `status`; no raw text column |
| `document_versions` | `(tenant_id, version_id)` | `doc_id`, `version_key`, `valid_range daterange`, `system_range tstzrange`, `bronze_sha256`, `parser_version`, `attribution_text`, `scan_passed`, `status` (`ingesting`,`active`,`superseded`,`quarantined`,`erased`) |
| `chunks` | `(tenant_id, id)` | `document_id`, `version_first_id`, `version_last_id`, `parent_id`, `kind`, `chunk_index`, `section_path`, `content`, `context_prefix` (A3 arm), `chunk_hash`, `valid_range`, `system_range`, `embed_gen`, `embedding halfvec(1024)` (children only), `tsv`, `tier_required`, `jurisdiction`; chunk <= 512 tokens (D12). Not partitioned (deferred, 2.5k chunks). `halfvec` is ASSUMPTION carried from v2; `vector(1024)` also works at this size |
| `embedding_generations` | `gen` | global (no `tenant_id`), `model_id`, `dim 1024`, `status` (`building`,`validating`,`active`,`retired`); written by migrations or by the owner step `owner_sql` (5.14) |
| `conversations` | `(tenant_id, id)` | `user_id`, `title` (redacted), `created_at`, `updated_at` |
| `messages` | `(tenant_id, id)` | `conversation_id`, `turn_id`, `role`, `content` (redacted), `status` (`complete`,`refused`,`interrupted`,`failed`), `model`, `prompt_version`, `citations jsonb`, `retrieval_chunk_ids uuid[]`, `retrieval_degraded`, `usage jsonb`, `refusal_code`. No month partitions in v3 |
| `turn_events` | `(tenant_id, turn_id, seq)` | SSE replay buffer, `user_id` (composite FK to `users`; the subject policy of 5.11 needs it), `event`, `data jsonb` (redacted), `request_hash`, `expires_at`; `seq 0` insert `ON CONFLICT DO NOTHING` enforces `Idempotency-Key` (a different hash returns 409) |
| `answer_cache` | `(tenant_id, cache_key)` | `answer` (redacted), `citations`, `source_document_ids uuid[]`, `expires_at`; UNLOGGED is ASSUMPTION (cache is lost at destroy anyway) |
| `ingest_jobs` | `(tenant_id, id)` | `source_id`, `connector`, `state` (`queued`,`running`,`done`,`failed`), `attempts`, `claimed_at`; polled `FOR UPDATE SKIP LOCKED` |
| `outbox` | `(tenant_id, id)` | D28 contract (5.6); `aggregate_id`, `aggregate_seq`, `event_type`, `schema_version`, `payload jsonb` (ids and hashes only), `created_at`, `published_at` |
| `quarantine_items` | `(tenant_id, id)` | `document_id`, `bronze_sha256`, `stage` (`scan`,`contract`), `rule`, `detail` (redacted); one table, no UI (ADR-034 change) |
| `erasure_ledger` | `(tenant_id, doc_key_hash, sha256)` | append-only tombstone, hashes only, no content; `request_id`, `requested_at` |
| `erasure_proof` | `(tenant_id, request_id)` | stores checked, rows removed per store, S3 probe result, `proved_at`; lands phase 4 (D13) |
| `llm_ledger` | `(id)` | spend ledger: `ts`, `provider`, `model`, `tokens_in`, `tokens_out`, `cost_usd`, `request_id`; exported to bootstrap S3 at env-down (D24); read by preflight |
| `langfuse_usage` | `(month)` | `month` (date, first of month), `units` (bigint); unit counter for the 50k Hobby cap ([09.3](09-observability.md#93-langfuse-hobby-and-unit-budget)); `fa_app` increments, exported to bootstrap S3 at env-down; global, no tenant column |
| `eval_scores` | `(tenant_id, id)` | `message_id`, `judge_model`, `metric`, `score`, `created_at`; `fa_app` has no grant |
| `feedback` | `(tenant_id, id)` | `message_id`, `user_id`, `score` (-1, 1), `comment` (redacted) |

Not carried from v2 (deferred or dropped): `source_registry` and `source_observations` with two-strike withdrawal (connector scope stops at 2 implementations, D11), `reconciliation_manifests` and `lineage_edges` (reconciliation later, ADR-034 change; erasure resolves scope by `doc_key` and `sha256`), `pseudonym_map`, `deletion_requests` queue (v3 erasure is a drill and function call, ADR-047), `tenant_usage`, `acl_change_requests` and the `acl-applier` (ACL changes are a seed or migration step in the demo; `acl_version` still bumps and keys the cache), partitions, `fund_rr_facts`. Each returns only through a new decision.

### 5.4 Roles (D13)

One login role per process; no `SET ROLE`. All NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOBYPASSRLS. Passwords random in Terraform, delivered via SSM.

| Role | Used by | Grants |
|---|---|---|
| `fa_owner` | `migrate` run-task only | owns all objects; creates policies; never used at runtime. NOCREATEROLE, so the first migrate runs as the RDS admin (0003 docstring) |
| `fa_app` | `api` container | SELECT on `chunks`, `documents`, `document_versions`, `tenants`, `users`, `embedding_generations`; SELECT/INSERT/UPDATE on `conversations`, `messages`, `turn_events`, `feedback`, `answer_cache`, `outbox`, `langfuse_usage`; `llm_ledger` INSERT plus SELECT (month-to-date `SUM(cost_usd)` for the budget guard); no write on content tables |
| `fa_worker` | `worker` container and ingest/erasure run-tasks | write on content tables for the ingest tenant scope (ASSUMPTION: also the `public` tenant, because v3 has no separate public-writer role); `ingest_jobs`, `quarantine_items`, `outbox` read/update; `erasure_ledger`, `erasure_proof` insert; DELETE on `answer_cache`; SELECT on `messages` (online eval reads the redacted turn); INSERT on `eval_scores`; UPDATE on `tenants` (`corpus_epoch`, `active_embed_gen` only) and on `embedding_generations` (status); column SELECT on `tenants` (`id`, `corpus_epoch`, `active_embed_gen`), `answer_cache` (`tenant_id`, `cache_key`, `source_document_ids`, `expires_at`) and `embedding_generations` (`gen`, `model_id`, `dim`, `status`); SELECT on content tables; `llm_ledger` INSERT plus month-to-date SELECT (ASSUMPTION: `llm_gateway` writes the spend of ingest embeddings and the online judge); no INSERT on `ingest_jobs`, `quarantine_items`, `outbox` and no SELECT on `erasure_ledger` yet ([10.3](10-open-questions.md)) |
| `fa_eval` | eval-probe run-task | `fa_app` grants, read-only except `llm_ledger` INSERT (ASSUMPTION: `llm_gateway` writes the spend), every policy pinned to the dedicated `eval` tenant plus `public` reads |

`seed` (tenants incl. `eval`, users, firm documents) runs as `fa_owner` in the `migrate` run-task, not as a runtime role. FORCE RLS binds `fa_owner` too, so seed needs its own policy ([10.3](10-open-questions.md)).

Startup and `/readyz` assert for the connected role: not superuser, not BYPASSRLS, owns no table, FORCE RLS on every table, pgvector >= 0.8, expected policies exist; failure refuses to start. A CI test fails on any `SECURITY DEFINER` function other than `erase_subject()` (owned by `fa_owner`, `search_path` fixed, EXECUTE only to `fa_worker`).

### 5.5 S3 layers and warehouse (D11, D14)

- `bronze/{tenant_id}/{sha256}`: raw bytes, immutable, content-addressed; identical bytes are a no-op. `silver/tenant_id=<id>/doc_id=<id>/version=<id>/`: sectioned Parquet (section path, text, hashes). `quarantine/`: versions that failed the ingest scan or a contract. `events/dt=<date>/`: outbox batches (ids and hashes, no text) written by the worker relay (prefix layout is ASSUMPTION). `gold/`: Parquet written by dbt.
- dbt-athena models: gold `corpus_stats` (chunks, documents, versions, quarantine count per tenant and source), `eval_results` (per run, arm, metric), `llm_usage` (tokens and cost per model and day). dbt tests are the data contracts (not-null, unique, accepted values, relationship); a failing contract writes a `quarantine_items` row, not a silent drop. Gold is rebuilt from `events/` and `silver/`, so it is disposable.
- Erasure probe warehouse side: plain Parquet, erase = rewrite the partition without the subject and rebuild gold, then assert 0 rows and that no S3 key holds the id ([05-1](05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047)). Iceberg time travel is deferred (ADR-047).
- Superseded (v2, GCP): BigQuery `fa_analytics` with `max_time_travel_hours = 48`, GCS buckets, dbt-bigquery marts, Dagster orchestration.

### 5.6 Ingest pipeline, outbox and connectors (D11, D28)

Flow (run-task `ingest`, and the standing `worker` relay). The `ingest` task has two containers, a `kong` sidecar (`essential=false`) and the job (`essential=true`, `dependsOn` kong HEALTHY); its model calls go through that Kong ([6](06-interfaces-and-contracts.md), ADR-054). The `worker` makes no model call for ingest or relay (its only model call is the sampled online judge, [13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation)).
1. `Connector.list()` / `fetch()` yields documents. Protocol with exactly 2 implementations: HTTP fetch (declared User-Agent, <= 10 req/s; SEC fair access, r5b-A5) and committed-file (S2 eCFR Part 275, S3 EUR-Lex).
2. Bronze write by sha256 (bronze cache in the bootstrap bucket avoids refetch on rebuild).
3. Parse and section; silver Parquet; ingest scan (injection patterns, PII scan); a hit moves the version to `quarantine/` and inserts `quarantine_items`.
4. Chunk <= 512 tokens with section path; contextual prefix for arm A3 only (`gpt-6-luna` through `/llm/aux`).
5. Embed: check `sha256(chunk)+model+dim` in the embedding cache; embed only misses with `text-embedding-3-small`, `dimensions=1024`, through the Kong sidecar on `/llm/embeddings` (no `input_type`: documents and queries are embedded the same way; max input 8,192 tokens; D35, ADR-056). Query latency is UNCONFIRMED (spike S-E1). A fresh env rebuild embeds only misses; the full corpus of ~2,600 chunks is <= 1.33M tokens, about $0.03 (ESTIMATE).
6. Publish tx: range merge, status flip, `corpus_epoch` bump last ([05-1](05-1-rls-indexes-versioning-and-deletion.md#513-bitemporal-versioning)); outbox row `IngestPublished`.
7. `dbt run` builds gold.

Outbox contract (the Kafka-later interface, D28): `event_id` UUIDv7 (idempotency key); order by `(aggregate_id, aggregate_seq)`; at-least-once; JSON-Schema per event type in `schemas/events/` (the S3 prefix `events/` holds the batches); no text payloads; partition key `tenant_id:aggregate_id`; the relay reads only rows with `xmin < pg_snapshot_xmin(pg_current_snapshot())` so commit-order gaps cannot reorder (cost: lag up to the longest open tx). Relay: `worker` polls `FOR UPDATE SKIP LOCKED`, writes batches to `events/` today, a Kafka producer later.

Corpus (D10): skeleton ships S2 (eCFR Part 275, committed). Phase 2 adds S3 (EUR-Lex, committed), S4 (legislation.gov.uk, script), S1 (SEC 497K, 50-fund sample, script). S5 is eval seed only. Sizes of S1/S3/S4 unmeasured; target ~2,000-2,600 chunks for S1-S4 (frame), design headroom 100k chunks on one HNSW index.

### 5.7 Tenancy overlay (D10, D27)

Three synthetic firms, each a generated internal manual, fee schedule and product shelf (generated offline, synthetic; ASSUMPTION: with the offline model `gpt-6.2-sol` at the standard rate, no Batch). `tier` 1 public / 2 firm / 3 restricted; `jurisdiction` US / EU / UK; public documents sit under tenant `public`, readable by every tenant; honeytoken strings per firm make leak = 0 testable. Seed: 3 firms, the dedicated `eval` tenant (for `fa_eval`), 9 Cognito users (B, section 5 step 1d). One cell `use1-a`; keys carry `cell_id`; `tenants.home_cell`; principal middleware returns 421 on mismatch; the signed directory is a static signed JSON in the repo; no tenant-move runtime, no multi-login.

### 5.8 Config keys (names proposed)

`DATABASE_URL` (SSM), `DB_POOL_SIZE=5`, `HNSW_EF_SEARCH=40`, `RRF_K=60`, `CHUNK_MAX_TOKENS=512`, `EMBED_MODEL=text-embedding-3-small`, `EMBED_DIM=1024`, `KONG_LLM_BASE_URL`, `KONG_LLM_API_KEY` (model keys are listed in [12.10](12-ai-system.md#1210-config-keys-v31-target)), `ANSWER_CACHE_TTL_S=86400`, `CONNECTOR_USER_AGENT`, `CONNECTOR_MAX_RPS=10`, `BRONZE_BUCKET`, `PERSIST_BUCKET`, `ATHENA_WORKGROUP`, `ATHENA_SCAN_CAP_BYTES=1073741824`, `HOME_CELL=use1-a`, `OUTBOX_POLL_MS` (to set).

### 5.9 Failure modes

| Failure | Behaviour |
|---|---|
| RDS stopped or down | chat 503 `UNAVAILABLE`; relay and ingest retry; env is disposable, rebuild from bronze cache |
| RDS 1 GB RAM | HNSW build and dbt temp fine at 2.5k chunks, not at 100k (to measure, re-size trigger) |
| Embedding call fails during ingest (OpenAI 429/5xx, or the Kong sidecar fails) | the gateway client retries with backoff (`EMBED_MAX_ATTEMPTS=3`, `EMBED_BACKOFF_MS=100`; Kong retries 0); job stays `queued`; cache hits unaffected |
| Ingest scan hit | version to `quarantine/`, never indexed |
| Connector blocked or rate-limited | job `failed` with attempts; committed-file sources unaffected |
| Outbox relay lag | `outbox_oldest_age_s` alarm ([09](09-observability.md#94-alarms-and-slos)); chat unaffected |
| Athena scan cap hit | dbt run fails; gold stale; chat unaffected |
| No backups (retention 0) | accepted: destroy-and-rebuild is the recovery path; rebuild embeds only cache misses |

### 5.10 Done-checks

- `migrate` creates all tables with FORCE RLS; `/readyz` assertions pass for each role.
- Ingest of S2 yields chunks <= 512 tokens, embeddings gen 1, HNSW index, gold models, 0 quarantine on clean input and 1 on an injected fixture.
- A second ingest of identical bytes writes no new rows and embeds nothing.
- Outbox relay test: at-least-once, order per aggregate, an open transaction delays but never reorders delivery.
- Rebuild after env-down re-embeds only embedding-cache misses.
