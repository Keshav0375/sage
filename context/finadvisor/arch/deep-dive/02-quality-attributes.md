> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 2. Quality attributes (v3, AWS)

Source: frame requirements, decision-v3 D9, D13-D16, D24, [decision-v3.1](../../library/research/r5/decision-v3.1.md) D31-D39, ADR-047, ADR-050, ADR-052, ADR-054 to ADR-057. Latency figures are budgets to be measured, not measurements. The v2 GCP figures (idle $40-55, demo month $110-160, Model Armor budget, BigQuery/Kafka erasure windows) are superseded and kept in git history.

### 2.1 Latency

| Metric | Target | Notes |
|---|---|---|
| Time to first token (TTFT) | p50 < 2.0 s, p95 < 3.5 s | cold demo env (first request after build) excluded; sentence gating adds ~350 ms to first visible text (D5; estimated for native citations, to be measured again in S-L1, D37) |
| Retrieval stage | p95 < 600 ms | hybrid SQL statement timeout 400 ms; embed in parallel with cache lookup (D9, 12.2) |
| Rerank (`gpt-6-luna`, one call, 30 candidates) | p95 < 700 ms | timeout 700 ms, then keep RRF order with `retrieval_degraded` (12.2). Luna inside 700 ms is UNCONFIRMED (S-E1) and the largest risk (D36) |
| Full answer | p95 < 8 s | **At risk, UNCONFIRMED.** `max_completion_tokens` 1200, answer <= 180 words. 800 output tokens at the earlier ~80 tok/s assumption is 10 s. With TTFT 1.57 s, 800 tokens inside 8 s needs ~124 tok/s; the terra rate is not known. If S-L1 shows less: shorten quotes, or Keshav accepts a new target (D37) |

Per-stage budget (p50 / p95 ms, tokens, failure handling) is [12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9). Anything touching OpenAI model latency is UNCONFIRMED until spikes S-L1 and S-E1 ([architecture](../architecture.md) part 6). Guard rule (D6): a guard whose p95 adds > 150 ms to the critical path moves to async-after-first-sentence or is dropped.

Two open risks of v3.1 ([10](10-open-questions.md)):
- Full answer p95 < 8 s is at risk with about 800 output tokens: about 124 tok/s is needed (ESTIMATE: 800 / (8 s - 1.57 s TTFT)). S-L1 measures it.
- Luna rerank at 2 QPS sustained needs about 18k x 120 = 2.2M tokens/min (ESTIMATE). This is above the Build tier limit of 2,000,000 TPM (https://platform.openai.com/docs/models/gpt-6-luna, read 2026-12-24). Fewer candidates or a higher tier fixes it. Which tier the account has stays UNCONFIRMED (S-L1).

### 2.2 Availability

| Profile | Target | Basis |
|---|---|---|
| Demo environment | No SLA; exists only between `env-up` and `env-down`, default TTL 10 h | D25 |
| Database | Single-AZ RDS, backups off; no DR | D19 (dev 6) |
| Entitlement revocation | TBD (not in decision-v3); v2 bound was 60 s via a principal cache TTL | D13, D27 |
| LLM outage | Degrade tier `gpt-6-luna`, then retrieval-only passages ($0); breaker opens after 5 fails in 30 s for 30 s. One vendor serves answer, degrade, rerank and embeddings: with OpenAI down the system falls to FTS only, RRF order and retrieval-only passages | D2, D31, 12.2 |

### 2.3 Scale envelope

| Dimension | Demo (built and tested) | Designed headroom |
|---|---|---|
| Tenants | 3 synthetic firms + `public` | TBD (not in decision-v3) |
| Users | <= 20 | TBD (not in decision-v3) |
| QPS | <= 2 sustained, 10 burst; max 8 LLM calls in flight, 2 s queue | frame, D9 |
| Corpus | S1-S4 ~2,000-2,600 chunks | 100k chunks on one HNSW index; partitions deferred, re-size RDS (1 GB RAM) before 100k (05) |
| Rate limits | OpenAI account rate tier UNCONFIRMED (S-L1); rerank at 2 QPS is ~2.2M tokens/min for luna (ESTIMATE); gateway throttles from `x-ratelimit-*` headers (UNCONFIRMED through Kong, S-K1); Kong `rate-limiting` value on `/llm/*` TBD (counts requests, not tokens) | D33, D36, D39 |

### 2.4 Quality gates (blocking)

Citation accuracy >= 0.95, faithfulness >= 0.90, cross-tenant/tier/jurisdiction leaks = 0, recall@k regression <= 2 points (frame; ADR-017 carried, gate per ADR-050). The committed `gate_thresholds.json` is invalid for the luna reranker and must be fitted again (D36). The PR gate is deterministic (replay smoke, 40 fixtures, 0 live calls, <= 5 min) until the judge is calibrated (D17, R2). Judge gate: TPR and TNR >= 0.8 on pooled dev+test over 150 labels; every pass rate Lee-corrected (D15). Release-gate details: [13.6](13-evaluation-and-llmops.md#136-release-gate).

### 2.5 Cost (monthly, us-east-1)

| Item | Number | Basis |
|---|---|---|
| AWS demo month (160 h up) | ~$22.3 (cap ~$30) | arithmetic in [architecture 13.1](../architecture.md) |
| AWS after destroy | < $1 | bootstrap S3 + ECR + Budgets |
| LLM + embed | alarm and hard stop $25/month; demo month of 500 requests ~$3.9 (upper); month-1 and steady-month totals: to recompute (v3.1 rates) | D24, D31 (ESTIMATE) |
| Per answered request | target <= $0.03 mean (~0.010 ESTIMATE). Gate refusal ~0.002 (rerank call); `INSUFFICIENT_CONTEXT` refusal ~0.0064; policy refusal in `guard_in` $0; answer-cache hit: query embed only | D9, D36 |
| Budgets | 2 AWS Budgets: USD 30 (80%, 100%) and USD 22 actual (preflight line) | D24, 09 |

Unit prices, $ per 1M tokens in / cached / out (D31): `gpt-6.1-terra` 1.00 / 0.05 / 5.00; `gpt-6-luna` 0.10 / 0.01 / 0.50; `gpt-6.2-sol` 2.00 / 0.10 / 10.00; `text-embedding-3-small` 0.02 (input). Ollama $0. The OpenAI Batch API (50% off) is not used in v3.1 (D33).

### 2.6 Other attributes

- Isolation: zero cross-tenant reads or writes; RLS FORCE on every table, leak matrix test on every PR (D13, D17).
- Cost control: ledger-based hard stop of live LLM calls at $25/month; `eval-run` takes `budget_usd` (D24).
- Operability: one developer; one Python image used by `api`, `worker` and `ecs run-task`; Terraform owns everything; build and destroy are workflows (D18, D25).
- Build and destroy: build <= 60 min (bootstrap excluded), destroy <= 25 min, sweep finds 0 env-tagged and 0 untagged billable resources (frame, ADR-052).

### 2.7 Erasure promise (ADR-047)

Lighter variant. Stores: Postgres (live), S3 `bronze/silver/quarantine`, Parquet gold. Mechanism: append-only `erasure_ledger` and `erase_subject()` (SECURITY DEFINER, `fa_owner`), then a simple `erasure_proof` row (D13). Warehouse probe: erase = rewrite plain Parquet and rebuild gold, assert 0 rows and no S3 key holds the id (D14). Lands in phase 4. Backups are off (`backup_retention_period=0`, D19), so no backup window exists. Traces: Langfuse deletion is provider-bound (carried, 09). The model provider (OpenAI) sits outside the promise (ADR-038, D38); its retention terms are UNCONFIRMED. Not in v3: signed receipts, canary drill, ledger replay, cross-system attestation (ADR-047). Windows per store class: TBD (not in decision-v3).

### 2.8 As-of correctness

`as_of` is a hard filter on the bitemporal `valid_range` + `system_range` (D13 `recorded_at`) model (D13); it comes from a date parser, else a UI chip, else the DB `current_date`, never from the model ([12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9) stage 4). The answer-cache key carries `as_of`, `acl_version`, `corpus_epoch` and `embed_gen` (D8). Boundary and DST tests: TBD (not in decision-v3); v2 text is in git history.

### 2.9 Reconciliation

Reconciliation job and quarantine UI are out of v3 (decision-v3 section 2: ADR-034 reduced to dbt tests as contracts + one quarantine table). The hourly reconcile checks of v2 are not carried.

### 2.10 Eval sizes (D15, D16, R1, R2)

| Set | Size | Notes |
|---|---|---|
| Golden set | 400 items in >= 80 clusters, <= 5 items per cluster; 150 human-verified spans; 150 judge labels; ~10-11 h human labelling | the frame wins over ADR-037's ~250; ADR-037's 40-cluster floor (200 items) is superseded |
| Confirmatory arms | A0 dense, A1 +hybrid/RRF, A2 = A1 + luna rerank, A3 = A2 + contextual prefix by luna; Holm m=3 | primary metric deterministic evidence-span recall@10; exploratory: rerank off / 15 / 30, Ollama as answer model, `AGENTIC_FOLLOWUP`, and the ADR-037 arms that do not need Voyage (the Voyage arms are removed) |
| Judge audit | cross-vendor on public + synthetic items; informational on ~50 items. The vendor of the cross-vendor audit is open ([10](10-open-questions.md)). | R3 |
| PR smoke | 40 fixtures, 0 live calls, <= 5 min | D17 |
| PII and injection sets | guard sets per release in [13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation); set sizes TBD (not in decision-v3) | injection ASR and PII sets measured by the harness (12.7) |
