> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 2. Quality attributes (v3, AWS)

Source: frame requirements, decision-v3 D9, D13-D16, D24, ADR-047, ADR-050, ADR-052. Latency figures are budgets to be measured, not measurements. The v2 GCP figures (idle $40-55, demo month $110-160, Model Armor budget, BigQuery/Kafka erasure windows) are superseded and kept in git history.

### 2.1 Latency

| Metric | Target | Notes |
|---|---|---|
| Time to first token (TTFT) | p50 < 2.0 s, p95 < 3.5 s | cold demo env (first request after build) excluded; sentence gating adds ~350 ms to first visible text (D5) |
| Retrieval stage | p95 < 600 ms | hybrid SQL statement timeout 400 ms; embed in parallel with cache lookup (D9, 12.2) |
| Rerank (`rerank-3-lite`) | p95 < 700 ms | timeout 700 ms, then keep RRF order with `retrieval_degraded` (12.2) |
| Full answer | p95 < 8 s | `max_tokens` 600 and <= 180 words keep this in reach (D3) |

Per-stage budget (p50 / p95 ms, tokens, failure handling) is [12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9). Anything touching Voyage or Sonnet 5.5 latency is UNCONFIRMED until spikes S-V1 and S-C1 ([architecture](../architecture.md) part 6). Guard rule (D6): a guard whose p95 adds > 150 ms to the critical path moves to async-after-first-sentence or is dropped.

### 2.2 Availability

| Profile | Target | Basis |
|---|---|---|
| Demo environment | No SLA; exists only between `env-up` and `env-down`, default TTL 10 h | D25 |
| Database | Single-AZ RDS, backups off; no DR | D19 (dev 6) |
| Entitlement revocation | TBD (not in decision-v3); v2 bound was 60 s via a principal cache TTL | D13, D27 |
| LLM outage | Degrade tier Haiku 5.5, then retrieval-only passages ($0); breaker opens after 5 fails in 30 s for 30 s | D2, 12.2 |

### 2.3 Scale envelope

| Dimension | Demo (built and tested) | Designed headroom |
|---|---|---|
| Tenants | 3 synthetic firms + `public` | TBD (not in decision-v3) |
| Users | <= 20 | TBD (not in decision-v3) |
| QPS | <= 2 sustained, 10 burst; max 8 LLM calls in flight, 2 s queue | frame, D9 |
| Corpus | S1-S4 ~2,000-2,600 chunks | 100k chunks on one HNSW index; partitions deferred, re-size RDS (1 GB RAM) before 100k (05) |
| Rate limits | Anthropic tier for a new key may cap near 50 RPM (UNCONFIRMED); gateway throttles from `anthropic-ratelimit-*` headers | proposal B questions |

### 2.4 Quality gates (blocking)

Citation accuracy >= 0.95, faithfulness >= 0.90, cross-tenant/tier/jurisdiction leaks = 0, recall@k regression <= 2 points (frame; ADR-017 carried, gate per ADR-050). The PR gate is deterministic (replay smoke, 40 fixtures, 0 live calls, <= 5 min) until the judge is calibrated (D17, R2). Judge gate: TPR and TNR >= 0.8 on pooled dev+test over 150 labels; every pass rate Lee-corrected (D15). Release-gate details: [13.6](13-evaluation-and-llmops.md#136-release-gate).

### 2.5 Cost (monthly, us-east-1)

| Item | Number | Basis |
|---|---|---|
| AWS demo month (160 h up) | ~$22.3 (cap ~$30) | arithmetic in [architecture 13.1](../architecture.md) |
| AWS after destroy | < $1 | bootstrap S3 + ECR + Budgets |
| LLM + embed | alarm and hard stop $25/month; month 1 ~$22, steady ~$10-15 | D24, proposal B section 7 (ESTIMATE) |
| Per answered request | <= $0.03 mean (0.014-0.02 estimated); refusal $0 LLM | D9 |
| Budgets | 2 AWS Budgets: USD 30 (80%, 100%) and USD 22 actual (preflight line) | D24, 09 |

Unit prices: Sonnet 5.5 $2 / $10 per MTok in/out, cache read 0.05x (frame). Batch API is 50% off.

### 2.6 Other attributes

- Isolation: zero cross-tenant reads or writes; RLS FORCE on every table, leak matrix test on every PR (D13, D17).
- Cost control: ledger-based hard stop of live LLM calls at $25/month; `eval-run` takes `budget_usd` (D24).
- Operability: one developer; one Python image used by `api`, `worker` and `ecs run-task`; Terraform owns everything; build and destroy are workflows (D18, D25).
- Build and destroy: build <= 60 min (bootstrap excluded), destroy <= 25 min, sweep finds 0 env-tagged and 0 untagged billable resources (frame, ADR-052).

### 2.7 Erasure promise (ADR-047)

Lighter variant. Stores: Postgres (live), S3 `bronze/silver/quarantine`, Parquet gold. Mechanism: append-only `erasure_ledger` and `erase_subject()` (SECURITY DEFINER, `fa_owner`), then a simple `erasure_proof` row (D13). Warehouse probe: erase = rewrite plain Parquet and rebuild gold, assert 0 rows and no S3 key holds the id (D14). Lands in phase 4. Backups are off (`backup_retention_period=0`, D19), so no backup window exists. Traces: Langfuse deletion is provider-bound (carried, 09). Model providers sit outside the promise (ADR-038). Not in v3: signed receipts, canary drill, ledger replay, cross-system attestation (ADR-047). Windows per store class: TBD (not in decision-v3).

### 2.8 As-of correctness

`as_of` is a hard filter on the bitemporal `valid_range` + `system_range` (D13 `recorded_at`) model (D13); it comes from a date parser, else a UI chip, else the DB `current_date`, never from the model ([12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9) stage 4). The answer-cache key carries `as_of`, `acl_version`, `corpus_epoch` and `embed_gen` (D8). Boundary and DST tests: TBD (not in decision-v3); v2 text is in git history.

### 2.9 Reconciliation

Reconciliation job and quarantine UI are out of v3 (decision-v3 section 2: ADR-034 reduced to dbt tests as contracts + one quarantine table). The hourly reconcile checks of v2 are not carried.

### 2.10 Eval sizes (D15, D16, R1, R2)

| Set | Size | Notes |
|---|---|---|
| Golden set | 400 items in >= 80 clusters, <= 5 items per cluster; 150 human-verified spans; 150 judge labels; ~10-11 h human labelling | the frame wins over ADR-037's ~250; ADR-037's 40-cluster floor (200 items) is superseded |
| Confirmatory arms | A0 dense, A1 +hybrid/RRF, A2 +rerank-3-lite, A3 +contextual retrieval (Haiku 5.5); Holm m=3 | primary metric deterministic evidence-span recall@10; the four ADR-037 arms are exploratory |
| Judge audit | cross-vendor on public + synthetic items; informational on ~50 items, free-tier provider or skipped | boss ruling 1, R3 |
| PR smoke | 40 fixtures, 0 live calls, <= 5 min | D17 |
| PII and injection sets | guard sets per release in [13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation); set sizes TBD (not in decision-v3) | injection ASR and PII sets measured by the harness (12.7) |
