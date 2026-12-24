> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 10. Open questions (v3, AWS)

Spikes and unverified facts only; every decided item is in `decision-logs.md` (ADR-040 to ADR-053) and [decision-v3](../../library/research/r5/decision-v3.md). Each spike is a phase 0 task (days 1-2, parallel, <= half a day, each blocks one decision; D26) and its result is recorded as an ADR addendum. The five spikes with gates and fallbacks are in [architecture part 6](../architecture.md#6-risks-and-unconfirmed-spikes). The v2 list (Kong `X-Serverless-Authorization`, private-DNS `run.app`, Cloud SQL start time, Model Armor latency, Identity Platform same-email, Confluent limits, BigQuery time travel, second-region prices, publisher-document legal view) is superseded and kept in git history.

### 10.1 Phase 0 spikes

| Id | Question | Gates | Fallback |
|---|---|---|---|
| S-A1 | CloudFront on the free plan; SSE through it; read timeout 30 s with 15 s pings | D22 edge, D5 | ALB HTTPS with an imported self-signed cert, SPA served by api |
| S-K1 | Kong 3.9.5 SSE no-buffer; which OSS plugins load unlicensed (rate-limiting, request-size-limiting, correlation-id, request-transformer) | D22, 06.5 | TBD (not in decision-v3) |
| S-C1 | `search_result` spec and field names; Haiku 5.5 and Sonnet 5.5 citation support; Sonnet 5.5 TTFT and thinking behaviour; Anthropic rate tier; cache write cost | D2, D3, D9 | degrade tier without native citations, `verification: partial` ([12.3](12-ai-system.md)) |
| S-V1 | Voyage latency, default dim, free tier | D9, D12 | none decided (TBD) |
| S-O1 | Python OTLP/SigV4 exporter to X-Ray | D24 | ADOT sidecar, then logs-only ([09.1](09-observability.md)) |
| S-D1 | Athena + dbt-athena on plain Parquet rewrite + gold rebuild | D14 | Parquet rewrite + proof row; Iceberg deferred (dev 7) |
| S-C2 | Cognito: same email in two tenants; custom attribute claim in the token | D21 | none decided (D27 says no multi-login) |
| Lambda | Lambda/EventBridge on the free plan | D25 TTL layer 2 (dev 5) | GitHub cron reaper only |

### 10.2 Unverified facts carried from proposal B (UNCONFIRMED)

pgvector iterative scan flags; cache write multiplier and Sonnet 5.5 thinking-token billing; CloudFront disable duration (affects the 25 min destroy cap); Cost Explorer API charge; S3 `force_destroy` on versioned objects; aws-nuke dry-run default and tag filters; ADOT sidecar status; free non-Anthropic judge for the informational audit (ASSUMPTION: a free API tier, else skipped); Anthropic API tier for a new key (may cap near 50 RPM); Batch support for Opus 5.5 (ASSUMPTION); Presidio DE/FR recall (unmeasured, English only); `halfvec(1024)` vs `vector(1024)` (ASSUMPTION carried from v2); Langfuse Hobby over-limit behaviour (unspecified, 09.3); HNSW build time and re-size trigger at 100k chunks on 1 GB RAM (05).
- Langfuse erasure (delete) path: Hobby deletion is provider-bound; open.
- RDS TLS enforcement: force_ssl and client verification not decided; open.
- env-admin IAM tag condition: restricting env-admin to env-tagged resources not decided; open.

Source: proposal B "UNCONFIRMED list", `memory/workflows/wf-20261213-1421-3a8e/proposals/B-production.md`.

### 10.3 Open after E1

| Question | Why it matters | Owner ticket |
|---|---|---|
| Should text search use an OR query or keywords instead of the current `websearch_to_tsquery`? (measure on the golden set) | a whole question must match all its words, so the FTS leg, also the only leg when degraded, can return nothing | E5-T10 |
| Should the gate accept with no score check while Voyage rerank is down? | weak retrieval can reach the LLM | E5-T10 |
| Should one parent be limited among the 6 rerank places? | children of one parent can fill several places with the same parent text | E5-T10 |
| What if `doc_version` is later than `as_of`? | the citation can name a version that did not exist on that date | E2-T4 (E6-T1 re-reads by `doc_version`) |
| When does `fa_worker` get INSERT on `ingest_jobs` and `outbox`? | it has SELECT and UPDATE only, so it cannot create jobs or events | E4-T2 |
| When does `fa_worker` get INSERT on `quarantine_items`? | it has SELECT and UPDATE only, so it cannot quarantine | E4-T8 |
| When does `fa_worker` get SELECT on `erasure_ledger`? | it can write the ledger but cannot read it back | E4-T10 |
| Which policy lets `fa_owner` seed under FORCE RLS? | a data migration runs as `fa_owner` and needs its own policy | E4-T11 |
| How is role creation run on RDS? | migration 0003 must run as an admin with CREATEROLE that owns the database | E7-T5 |
| Should a client `X-Request-Id` be checked for length and format? | it goes to each log line and back in the response header with no check | E8-T8 |
| Should the handlers in `src/main.py` stop logging exception text? | they log `str(exc)` and tracebacks; driver messages can hold values (`hide_parameters` hides only bound parameters) | E8-T8 (E2-T4 for its own route) |
| Should `LANGFUSE_HOST` get the https and userinfo check of the other URLs? | it has no check, and the Langfuse keys are sent to that host | E2-T8 |
| How should the static `valid_range @>` guard cover what it misses? | it misses comma joins, built strings, quoted names and files outside `src/retrieval`, and a predicate in a comment counts as present | E6-T1 (it adds the next chunk re-read SQL) |
| Should `refetch_cited_chunks` key chunks by tenant and id? (theoretical) | the primary key is `(tenant_id, id)`, so the same UUID in the own and the public tenant would check the wrong row | E6-T1 |
