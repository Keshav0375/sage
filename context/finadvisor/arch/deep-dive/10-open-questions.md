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
