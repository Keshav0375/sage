> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 2. Quality attributes (v3, AWS)

Source: frame requirements, decision-v3 D9, D13-D16, D24, [decision-v3.1](../../library/research/r5/decision-v3.1.md) D31-D39, [decision-v3.2](../../library/research/r5/decision-v3.2.md) D41-D50, ADR-047, ADR-050, ADR-052, ADR-054 to ADR-067, [decision-v3.3](../../library/research/r6/decision-v3.3.md) (ADR-068 to ADR-072). Latency figures are budgets to be measured, not measurements. The v2 GCP figures (idle $40-55, demo month $110-160, Model Armor budget, BigQuery/Kafka erasure windows) are superseded and kept in git history.

### 2.1 Latency

| Metric | Target | Notes |
|---|---|---|
| Time to first token (TTFT) | p50 < 2.0 s, p95 < 3.5 s | cold demo env (first request after build) excluded; sentence gating adds ~350 ms to first visible text (D5; estimated for native citations, to be measured again in S-L1, D37) |
| Retrieval stage | p95 < 600 ms | hybrid SQL statement timeout 400 ms; embed in parallel with cache lookup (D9, 12.2) |
| Rerank (`gpt-6-luna`, one call, 15 candidates) | p95 < 700 ms | hard timeout 1,500 ms, no retry; no score means passages only (D43, D44). Timeouts + errors must be <= 0.3% of calls. Luna latency is UNCONFIRMED (S-E1) and a large risk ([12](12-ai-system.md)) |
| Full answer | p95 < 8 s | **At risk, UNCONFIRMED.** `max_completion_tokens` 1200, answer <= 180 words. 800 output tokens at the earlier ~80 tok/s assumption is 10 s. With TTFT 1.57 s, 800 tokens inside 8 s needs ~124 tok/s; the terra rate is not known. If S-L1 shows less: shorten quotes, or Keshav accepts a new target (D37) |

Per-stage budget (p50 / p95 ms, tokens, failure handling) is [12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9). Anything touching OpenAI model latency is UNCONFIRMED until spikes S-L1 and S-E1 ([architecture](../architecture.md) part 6). Guard rule (D6): a guard whose p95 adds > 150 ms to the critical path moves to async-after-first-sentence or is dropped.

Two open latency and capacity risks ([10](10-open-questions.md)):
- Full answer p95 < 8 s is at risk with about 800 output tokens: about 124 tok/s is needed (ESTIMATE: 800 / (8 s - 1.57 s TTFT)). S-L1 measures it.
- OpenAI tokens per minute: on the Build tier terra fits about 2.4 QPS and 15-candidate luna rerank about 3.6 QPS (ESTIMATE, decision-v3.2 section 1). Which tier the account has stays UNCONFIRMED (S-L1).

### 2.2 Availability

| Profile | Target | Basis |
|---|---|---|
| Demo environment | No SLA; exists only between `env-up` and `env-down`, default TTL 10 h | D25 |
| Demo database | Single-AZ RDS, backups off; no DR | D19 (dev 6) |
| Prod answers (ASSUMPTION) | 99.5% full answers; 99.9% "answer or passages" | decision-v3.2 |
| Prod recovery (ASSUMPTION) | RPO 5 min; RTO 2 min for a lost zone, 2 h for a restore; one region, a lost region is not covered. Cases: [7.0](07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery) | D42, D48 |
| Entitlement revocation | TBD (not in decision-v3); v2 bound was 60 s via a principal cache TTL | D13, D27 |
| Kong (internal `/llm/*` service) | Kong is on the 99.5% full-answer path, not on the 99.9% "answer or passages" path. All Kong tasks down: every question gets passages only. Prod keeps at least 2 tasks and alarms on healthy < 2 ([ADR-071](../decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb), [7.0](07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery)) | [decision-v3.3](../../library/research/r6/decision-v3.3.md) section 3 |
| LLM outage (both profiles) | Degrade tier `gpt-6-luna`, then retrieval-only passages ($0); breaker per process opens after 5 fails in 30 s for 30 s, a 429 does not open it. One vendor serves answer, degrade, rerank and embeddings: with OpenAI down the system searches by FTS (OR words) and returns passages only | D2, D31, D43, D44, 12.2 |

### 2.3 Scale envelope

| Dimension | Demo (built and tested) | Designed headroom |
|---|---|---|
| Tenants | 3 synthetic firms + `public` | TBD (not in decision-v3) |
| Users | <= 20 | TBD (not in decision-v3) |
| QPS | <= 2 sustained, 10 burst; 100 LLM slots per process (memory guard only), 2 s queue | frame, D9, D43 |
| Corpus | S1-S4 ~2,000-2,600 chunks | 100k chunks on one HNSW index; partitions deferred, re-size RDS (1 GB RAM) before 100k (05) |
| Rate limits | OpenAI account rate tier UNCONFIRMED (S-L1); gateway sheds load from `x-ratelimit-*` headers (UNCONFIRMED through Kong, S-K1); request limits: WAF per IP, an api fuse per task ([08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)), api 6/min per user and default 120/min per tenant; Kong on `/llm/*` is a high loop guard | D33, D43, D47 |

**Prod load steps** (ASSUMPTION; questions per second at peak; monthly = QPS x 0.25 average-to-peak x 22 days x 10 h x 3,600 s; an open turn lasts 12.3 s):

| Step | Peak QPS | Questions a month | Turns open at peak |
|---|---|---|---|
| L1 | 1 | 198k | 12 |
| L2 | 10 | 1.98M | 123 |
| L3 | 50 | 9.9M | 615 |

Each step needs a load test first (1.5x the peak for 30 min). Task, database and Valkey sizes per step: [04](04-components-and-responsibilities.md). OpenAI tier per step: [12](12-ai-system.md).

### 2.4 Quality gates (blocking)

Citation accuracy >= 0.95, faithfulness >= 0.90, cross-tenant/tier/jurisdiction leaks = 0, recall@k regression <= 2 points (frame; ADR-017 carried, gate per ADR-050). The committed `gate_thresholds.json` is invalid for the luna reranker and must be fitted again (D36). The PR gate is deterministic (replay smoke, 40 fixtures, 0 live calls, <= 5 min) until the judge is calibrated (D17, R2). Judge gate: TPR and TNR >= 0.8 on pooled dev+test over 150 labels; every pass rate Lee-corrected (D15). Release-gate details: [13.6](13-evaluation-and-llmops.md#136-release-gate).

### 2.5 Cost (monthly, us-east-1)

**Demo**

| Item | Number | Basis |
|---|---|---|
| AWS demo, per 160 h up | ~$30.1 (ESTIMATE 30.08; accepted as about $30) | table below; [ADR-075](../decision-logs.md#adr-075-demo-runs-the-real-kong-path) |
| AWS after destroy | < $1 | bootstrap S3 + ECR + Budgets |
| LLM + embed | tenant budgets add up to $25/month; demo month of 500 requests ~$3.4 (upper: 350 x 0.0094 + 150 x 0.001); other demo totals: [12.9](12-1-token-limits-and-cost.md#129-cost-and-latency-per-request-estimate-d31-d36) | D24, D31, D45 (ESTIMATE) |
| Per answered request | target <= $0.03 mean (~0.0094 ESTIMATE). Gate refusal ~0.001 (rerank call); `INSUFFICIENT_CONTEXT` refusal ~0.0054; policy refusal in `guard_in` $0; answer-cache hit: query embed only | D9, D36, D43 |
| Budgets | 2 AWS Budgets: USD 30 (80%, 100%) and USD 28 actual (preflight line) | D24, [9.4](09-observability.md#94-alarms-and-slos) |

| Demo AWS per 160 h (ESTIMATE) | Arithmetic | USD |
|---|---|---|
| Demo before v3.3 (ADR-052) | decision-v3.2 section 4 | 22.30 |
| Kong task | 160 h x $0.01975 | 3.16 |
| Internal ALB (LCU not counted) | 160 h x $0.0225 | 3.60 |
| One public IPv4 | 160 h x $0.005 | 0.80 |
| Third WAF rule (16 KB) | $1 a month x 160 / 730 h | 0.22 |
| **Total** | | **30.08** |

- The `env-up` preflight spend stop is **$28**: $30 less one 10 h session at about $1.9 (ASSUMPTION). At $0.188 an hour it is reached after about 149 h (ESTIMATE).
- The demo has no NAT. A NAT per zone would add 160 x 2 x $0.045 = $14.40.
- Fallback, only if the 25 min destroy cap fails in the first skeleton: a Kong sidecar in the one task and no internal ALB, about $22.3.

Unit prices, $ per 1M tokens in / cached / out (D31): `gpt-6.1-terra` 1.00 / 0.05 / 5.00; `gpt-6-luna` 0.10 / 0.01 / 0.50; `gpt-6.2-sol` 2.00 / 0.10 / 10.00; `text-embedding-3-small` 0.02 (input). The OpenAI Batch API (50% off) is not used in v3.1 (D33).

**Prod, USD a month** (ESTIMATE quantities; us-east-1 on demand; cache hits 0%, the worst case). Price sources and read dates: [decision-v3.3](../../library/research/r6/decision-v3.3.md) section 9 for the platform lines, [decision-v3.2](../../library/research/r5/decision-v3.2.md) section 4 for the rest (`[..]` are its evidence line tags). Fargate ARM: $0.03238 per vCPU-h, $0.00356 per GB-h.

| Line | Arithmetic | L1 | L2 | L3 |
|---|---|---|---|---|
| Fargate `api` | 1,460 h x $0.0395; 1,988 h and 4,100 h x $0.079 | 57.67 | 157.05 | 323.90 |
| Fargate `kong` | 1,460 h x $0.01975; 1,460 h and 2,190 h x $0.0395 | 28.84 | 57.67 | 86.51 |
| Fargate `worker` | 730 h; 1,460 h; 1,460 h x $0.01975 | 14.42 | 28.84 | 28.84 |
| Fargate jobs | 20 h x $0.079 | 1.58 | 1.58 | 1.58 |
| Public IPv4 | 4 x 730 x $0.005 (2 public ALB, 2 NAT) | 14.60 | 14.60 | 14.60 |
| Public ALB | 730 x $0.0225 + 0.5 / 2 / 8 LCU x 730 x $0.008 | 19.35 | 28.11 | 63.15 |
| Internal ALB | same arithmetic (ASSUMPTION: no more LCU than the public ALB) | 19.35 | 28.11 | 63.15 |
| NAT, 2 zones | 2 x 730 x $0.045 + 29.7 / 297 / 1,485 GB x $0.045 | 67.04 | 79.07 | 132.53 |
| RDS Multi-AZ | 730 x $0.129 / $0.337 / $0.674 [D48-D50] | 94.17 | 246.01 | 492.02 |
| RDS storage | 50 / 100 / 400 GB x $0.23 [D54] | 11.50 | 23.00 | 92.00 |
| Valkey, 2 nodes | 2 x 730 x $0.0128 / $0.0256 / $0.052 [D8-D10] | 18.69 | 37.38 | 75.92 |
| WAF | $5 + 3 rules + 0.99M / 9.9M / 49.5M requests x $0.60/M [C59-C61], + $1 for the 16 KB rule | 9.59 | 14.94 | 38.70 |
| CloudFront | first 10M requests free; 39.5M x $0.01/10k [C50-C51] | 0.00 | 0.00 | 39.50 |
| Logs, metrics, alarms | 1 / 10 / 50 GB x $0.53 + 15 x $0.30 + 12 x $0.10 [C66-C69] | 6.23 | 11.00 | 32.20 |
| Cognito | users over 10,000 x $0.015; 300 / 3,000 / 15,000 users [C73-C74] | 0.00 | 0.00 | 75.00 |
| **AWS subtotal** | | **363.03** | **727.36** | **1,559.60** |
| terra fresh input | 4.3k x $1.00/M a question [K55] | 851.40 | 8,514.00 | 42,570.00 |
| terra cached input | 1.8k x $0.05/M | 17.82 | 178.20 | 891.00 |
| terra output | 800 x $5.00/M | 792.00 | 7,920.00 | 39,600.00 |
| luna rerank, 15 candidates | 9k x $0.10/M + 150 x $0.50/M [K56] | 193.05 | 1,930.50 | 9,652.50 |
| query embedding | 40 x $0.02/M [K57] | 0.16 | 1.58 | 7.92 |
| **OpenAI subtotal** | $0.0093658 a question | **1,854.43** | **18,544.28** | **92,721.42** |
| Langfuse Core | $29 + overage; 12 units, sample 10 / 10 / 2% [K82-K83] | 40.01 | 197.32 | 197.32 |
| **Total** | | **2,257.47** | **19,468.96** | **94,478.34** |

- What moves the total (L1 / L2 / L3): 30 rerank candidates +$193 / +$1,931 / +$9,653; default prompt caching +$257 / +$2,574 / +$12,870; regional processing +10% of OpenAI [K61]; each 10% of real cache hits about -10% of OpenAI.
- Platform lines alone (Fargate, IPv4, both ALBs, NAT): 222.85 / 395.03 / 714.26, or 9.9% / 2.0% / 0.8% of the total.
- NAT data: 150 KB a question (ASSUMPTION).
- Not priced: S3, Athena, ECR (storage $0.10 per GB-month; basic scan price UNCONFIRMED), SSM, SNS, cross-zone traffic, domain, Route 53 (also the internal ALB name), the `open_streams` metric and the two new alarms, snapshots, tax, history summaries, online judge.
- The two Kong alarms cost about $0.20 a month more and are not in the table (ESTIMATE).

### 2.6 Other attributes

- Isolation: zero cross-tenant reads or writes; RLS FORCE on every table, leak matrix test on every PR (D13, D17).
- Cost control: a monthly budget per tenant, reserved before the paid call and settled after it; over budget means passages only for that tenant; `eval-run` takes `budget_usd` (D24, D45; [9.5](09-observability.md#95-spend-control)).
- Operability: one developer; one Python image (`fa-api`) used by `api`, `worker` and `ecs run-task`, and one Kong image (`fa-kong`); Terraform owns everything; build and destroy are workflows (D18, D25).
- Build and destroy: build <= 60 min (bootstrap excluded), destroy <= 25 min, sweep finds 0 env-tagged and 0 untagged billable resources (frame, ADR-052).

### 2.7 Erasure promise (ADR-047)

Lighter variant. Stores: Postgres (live), Valkey (purged through the outbox), S3 `bronze/silver/quarantine`, Parquet gold. Mechanism: append-only `erasure_ledger` and `erase_subject()` (SECURITY DEFINER, `fa_owner`), then a simple `erasure_proof` row (D13). Warehouse probe: erase = rewrite plain Parquet and rebuild gold, assert 0 rows and no S3 key holds the id (D14). Lands in phase 4. Demo: backups are off (`backup_retention_period=0`, D19), so no backup window exists. Prod: erased data can live in backups for up to 14 days, and customers are told; after a restore, erasures are replayed from S3 tombstones ([5.15](05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047), D48). Traces: Langfuse deletion is provider-bound (carried, 09). The model provider (OpenAI) sits outside the promise (ADR-038, D38); its retention terms are UNCONFIRMED. Not in v3: signed receipts, canary drill, cross-system attestation (ADR-047). Windows per store class: TBD (not in decision-v3).

### 2.8 As-of correctness

`as_of` is a hard filter on the bitemporal `valid_range` + `system_range` (D13 `recorded_at`) model (D13); it comes from a date parser, else a UI chip, else the DB `current_date`, never from the model ([12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9) stage 4). The answer-cache key carries `as_of`, `acl_version`, `corpus_epoch` and `embed_gen` (D8). Boundary and DST tests: TBD (not in decision-v3); v2 text is in git history.

### 2.9 Reconciliation

Reconciliation job and quarantine UI are out of v3 (decision-v3 section 2: ADR-034 reduced to dbt tests as contracts + one quarantine table). The hourly reconcile checks of v2 are not carried.

### 2.10 Eval sizes (D15, D16, R1, R2)

| Set | Size | Notes |
|---|---|---|
| Golden set | 400 items in >= 80 clusters, <= 5 items per cluster; 150 human-verified spans; 150 judge labels; ~10-11 h human labelling | the frame wins over ADR-037's ~250; ADR-037's 40-cluster floor (200 items) is superseded |
| Confirmatory arms | A0 dense, A1 +hybrid/RRF, A2 = A1 + luna rerank, A3 = A2 + contextual prefix by luna; Holm m=3 | primary metric deterministic evidence-span recall@10; exploratory: rerank off; 15 vs 30 candidates (15 is released only if recall@6 and refusal precision stay within 2 points of 30, D43); `AGENTIC_FOLLOWUP`, and the ADR-037 arms that do not need Voyage (the Voyage arms are removed) |
| Judge audit | cross-vendor on public + synthetic items; informational on ~50 items. The vendor of the cross-vendor audit is open ([10](10-open-questions.md)). | R3 |
| PR smoke | 40 fixtures, 0 live calls, <= 5 min | D17 |
| PII and injection sets | guard sets per release in [13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation); set sizes TBD (not in decision-v3) | injection ASR and PII sets measured by the harness (12.7) |
