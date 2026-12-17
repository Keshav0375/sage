# finadvisor: architecture

Binding. Top-down view of FinAdvisor v3 ("AI-system-centred RAG on the AWS free plan, one cell, demo-on-demand"). It restates the decision record [decision-v3](../library/research/r5/decision-v3.md) (D1-D28, ADR-040 to ADR-053) and the deep-dive files, and adds nothing. Map: [architecture-diagram.md](architecture-diagram.md). Detail: [deep-dive/README.md](deep-dive/README.md). Decisions: [decision-logs.md](decision-logs.md). Status: [state.md](state.md). Build order: [../epic/plan.md](../epic/plan.md). Frame: `memory/workflows/wf-20261213-1421-3a8e/design-frame.md`. Evidence: [r5 synthesis](../library/research/r5/synthesis.md), [r5b synthesis](../library/research/r5b/synthesis.md). v2 (GCP) text is history; v3 supersedes it per ADR-040 to ADR-053.

## 1. Goal and intent
A personal learning project: how a production AI system is built end to end. A compliance-aware RAG assistant for wealth advisors over a real public corpus (S2 eCFR Part 275 in the skeleton; S3, S4, S1 in phase 2; S5 eval seed only, D10). No real clients, not an authorised firm, nothing paid beyond the AWS free plan (us-east-1) and Langfuse Hobby (R5 free option wins every tie). Three synthetic firms overlay the public documents: tier 1/2/3, jurisdiction US/EU/UK, public documents under tenant `public`, honeytokens per firm (D10). Every claim is cited; tier and jurisdiction access is enforced in the database. Python FastAPI backend, React + TypeScript SPA. Manual-dispatch GitHub Actions build everything from scratch in order, then destroy it so no billable resource remains (D25).
Detail: [01](deep-dive/01-context-and-goals.md). ADRs: ADR-040, ADR-053.

## 2. Quality targets (numbers)
Source: frame requirements; D9; D15-D16.
- Latency (budgets, not measurements): TTFT p50 < 2.0 s, p95 < 3.5 s; retrieval stage p95 < 600 ms; rerank p95 < 700 ms; full answer p95 < 8 s; cold first request after build excluded (D9).
- Scale (demo): 3 synthetic firms, <= 20 users, <= 2 QPS sustained, 10 QPS burst; ~2,000-2,600 chunks; design headroom 100k chunks on one HNSW index (frame).
- Quality gates: citation accuracy >= 0.95, faithfulness >= 0.90, cross-tenant/tier/jurisdiction leaks = 0, recall@k regression <= 2 points (frame).
- Eval: golden set 400 items in >= 80 clusters (<= 5 per cluster); 150 human-verified core items; 150 judge labels; judge gate TPR and TNR >= 0.8; human labelling ~10-11 h; PR eval smoke 40 fixtures, 0 live calls, <= 5 min (D15, D16, D17, R1, R2).
- LLM cost: mean <= $0.03 per answered request; refusal costs $0 LLM; hard stop of live LLM calls at $25/month (D9, D24).
- Delivery: build workflow <= 60 min (bootstrap excluded), destroy <= 25 min, post-destroy sweep finds 0 env-tagged and 0 untagged billable resources (frame, ADR-052).
- Erasure: ledger + `erase_subject()` + proof row in phase 4; probe on plain Parquet (D13, D14, ADR-047).
Detail: [02](deep-dive/02-quality-attributes.md), [13](deep-dive/13-evaluation-and-llmops.md). ADRs: ADR-044, ADR-047, ADR-050, ADR-052.

## 3. System context
Advisors and tenant admins reach the platform through CloudFront (HTTPS on `*.cloudfront.net`). The platform verifies Cognito tokens, calls Anthropic (Messages, Batches) and Voyage (embed, rerank) directly from the in-process `llm_gateway`, sends traces to Langfuse Hobby and X-Ray, and reads public sources read-only (D22, D21, D24). No Kong on LLM egress (R4). Prompt, embedding and rerank inputs leave AWS to Anthropic and Voyage (ADR-038, carried).
Detail: [03](deep-dive/03-system-context-and-boundaries.md). ADRs: ADR-038, ADR-041, ADR-042, ADR-043.

## 4. Components and how a request flows
Compute (D18): ONE ECS service `app`, one Fargate ARM task (1 vCPU / 2 GB) with three containers on localhost: `kong` (edge only), `api`, `worker` (standing outbox relay). Ingest, migrate, eval-probe and drills are `ecs run-task` of the api image. The SPA is on S3 behind CloudFront (OAC); no frontend task.
Edge (D22): CloudFront (WAF flag default on) -> ALB (HTTP; locked by CloudFront prefix list + secret header; idle timeout 300 s) -> Kong 3.9.5 DB-less (strip identity headers, rate limit, size limit, correlation id, no-buffer SSE) -> `api`.
Chat request (D1, D9; per-stage table in [12.2](deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9)): JWT verify against cached JWKS and principal (tenant, role, tiers, home cell; 421 on mismatch), `guard_in` (size cap, Presidio, injection heuristics, `as_of`), answer-cache lookup in parallel with query embed, hybrid SQL under RLS (HNSW + FTS, RRF k=60), rerank-3-lite top 6, confidence gate (refusal costs $0 LLM), then `llm_gateway` (budget guard, concurrency slot, breaker) and a streamed Sonnet 5.5 call with native Citations; sentence-gated SSE with verifiers; outbox rows in the same transaction.
Detail: [04](deep-dive/04-components-and-responsibilities.md), [04-1](deep-dive/04-1-key-flows.md), [12](deep-dive/12-ai-system.md). ADRs: ADR-040, ADR-041, ADR-043, ADR-044.

## 5. How a document flows (ingest)
Connectors (Connector Protocol, 2 implementations) list, diff and fetch from public sources; bytes go to S3 `bronze/` (immutable, sha256); an ingest scan sends failures to `quarantine/`; passes go through Presidio, chunking (<= 512 tokens, section path) and Parquet to `silver/`, then embedding (voyage-4 family, dim 1024) and indexing under an active-generation pointer (D11, D12). All of this runs inside the `ecs run-task` ingest (`50-ingest-index`, api image), which writes `ingest_jobs` and `outbox` rows; the standing `worker` only relays `outbox` rows (`SKIP LOCKED`) and does not embed or index. Athena + Glue + dbt-athena build gold `corpus_stats`, `eval_results`, `llm_usage` (D14). An embedding cache and a bronze cache in a bootstrap persist bucket mean rebuilds embed only misses (D12). The Kafka runtime is a later lane; only the D28 outbox contract is built (ADR-046).
Detail: [04-1](deep-dive/04-1-key-flows.md), [05](deep-dive/05-data-model-and-storage.md), [06](deep-dive/06-interfaces-and-contracts.md). ADRs: ADR-046, ADR-047.

## 6. Risks and unconfirmed spikes
Nothing here is decided; each spike runs in phase 0 (days 1-2, parallel, <= half a day each, each blocks one decision; D26). Fallbacks are already decided where noted.

| Spike | Unconfirmed | Gates | Fallback |
|---|---|---|---|
| S-C1 | `search_result` field names and limits; Haiku 5.5 citation support; Sonnet 5.5 TTFT and thinking behaviour; Anthropic rate tier; cache write cost | D2 degrade tier, D3 answer contract, D9 TTFT budget ([12.14](deep-dive/12-ai-system.md#1214-open-unconfirmed-kept-for-architecture-section-6)) | Degrade tier answers without native citations, verifier marks `verification: partial` (12.3) |
| S-V1 | Voyage latency, default dim, free tier | D12 embeddings, D9 retrieval and rerank budgets | Set by the spike; none decided (TBD) |
| S-A1 | CloudFront on the free plan, SSE through it, read timeout 30 s with 15 s pings | D22 edge, D5 streaming | ALB HTTPS with imported self-signed cert, SPA served by api (D22) |
| S-O1 | Python OTLP/SigV4 exporter to X-Ray | D24 infra traces | ADOT sidecar, then logs-only ([9.1](deep-dive/09-observability.md)) |
| S-D1 | Athena + dbt-athena behaviour on plain Parquet rewrite and gold rebuild | D14 warehouse and erasure probe | Parquet rewrite + proof row (dev 7); Iceberg deferred |

Also open: Langfuse erasure (delete) path (Hobby deletion is provider-bound); RDS TLS enforcement (`rds.force_ssl`, client verify); env-admin IAM tag condition (scope env-admin to env-tagged resources). Also open (frame-listed, outside the five): S-K1 (Kong 3.9.5 SSE no-buffer and OSS plugins loading unlicensed) and S-C2 (Cognito same email in two tenants, custom attribute claim) (D26). Conditional pieces: dev 3 (CloudFront edge) depends on S-A1; dev 5 (bootstrap Lambda reaper, layer 2 of the TTL) is conditional on the Lambda/EventBridge free-plan spike (D25). ASSUMPTION: the Anthropic API tier for a new key may cap near 50 RPM (UNCONFIRMED); the gateway throttles from `anthropic-ratelimit-*` headers (proposal B, questions). Other risks: sentence gating costs ~350 ms TTFT (D5); the human labelling chain (~10-11 h, serial) is the longest item (D26); the free-plan account ends at 6 months and the preflight refuses within 14 days of it (D25).
Detail: [10](deep-dive/10-open-questions.md). ADRs: ADR-052, ADR-053.

## 7. Data and storage
One RDS PostgreSQL 17 `db.t4g.micro`, single-AZ, private subnets, pgvector 0.8.1, async pool 5, no RDS Proxy, backups off, no log exports (D19). Pool tenancy with RLS FORCE on every table and four roles (`fa_owner`, `fa_app`, `fa_worker`, `fa_eval`); bitemporal `valid_range` + `system_range` (D13 `recorded_at`) with `as_of` as a hard filter; `chunks` not partitioned (deferred, ~2.5k chunks) with HNSW m=16, ef_construction=64, ef_search=40; `embedding_generations` + active pointer (D12, D13). Answer cache = Postgres table, exact sha256 key, TTL 24 h, hit re-verifies under RLS; no Valkey (D8, ADR-048). S3 holds bronze/silver/quarantine, env buckets and the bootstrap bucket (state, evals, ledger, caches); Athena/Glue hold gold (D14).
Detail: [05](deep-dive/05-data-model-and-storage.md), [05-1](deep-dive/05-1-rls-indexes-versioning-and-deletion.md). ADRs: ADR-040, ADR-046, ADR-048, ADR-049.

## 8. Tenancy and security
Cognito one pool, admin-created users, immutable `custom:tenant_id` and `custom:role`, managed login with Authorization-code + PKCE; the api verifies iss, aud, token_use, exp against cached JWKS; Kong does not verify JWTs (D21). Identity comes only from a verified token, entitlements from the DB. Tenant boundary is RLS, tested by a leak matrix. VPC: 2 public + 2 private (RDS only) subnets, no NAT, S3 gateway endpoint, task SG inbound from ALB only, egress 443 plus 5432 to the RDS SG (D20). Secrets in SSM Parameter Store SecureString injected by ECS `secrets`; no Secrets Manager (D23). Guards (D6): Presidio, injection heuristics, spotlighted results, ingest scan + quarantine, output verifiers, PII-out scan; no Model Armor, no Cloud DLP, no hot-path ApplyGuardrail. Demo compliance floor: informational only, standing disclaimer, no personalised advice (r5-Q3).
Detail: [08](deep-dive/08-security-and-privacy.md), [12.7](deep-dive/12-ai-system.md#127-guardrails-d6-adr-045). ADRs: ADR-041, ADR-042, ADR-045.

## 9. One cell, cell-ready keys
One cell `use1-a`. Keys carry `cell_id`, `tenants.home_cell`; principal middleware returns 421 on a mismatch; the directory is static signed JSON in the repo. No tenant-move runtime, no multi-login, no second region (D27, ADR-049). v2 cell runtime text in [04-2](deep-dive/04-2-source-lifecycle-and-cells.md) and [07](deep-dive/07-scaling-failure-modes-and-recovery.md) is superseded.
Detail: [05](deep-dive/05-data-model-and-storage.md). ADRs: ADR-049.

## 10. Data lifecycle and deletion
Append-only `erasure_ledger`, `erase_subject()` (SECURITY DEFINER, `fa_owner`, EXECUTE to `fa_worker`) and a simple `erasure_proof` row; lands in phase 4. Warehouse probe on plain Parquet: erase = rewrite + rebuild gold, assert 0 rows and no S3 key holds the id; Iceberg deferred. No signed receipts, no canary drill, no ledger replay in v3 (D13, D14, ADR-047).
Detail: [05-1](deep-dive/05-1-rls-indexes-versioning-and-deletion.md). ADRs: ADR-047.

## 11. AI system, RAG and evaluation
Retrieve-first fixed workflow, no tool loop on the default path; `AGENTIC_FOLLOWUP` (max 2 extra rounds) is a flagged exploratory arm (D1). Models (D2): Sonnet 5.5 answer, Haiku 5.5 degrade tier, retrieval-only passages as the last tier ($0), Opus 5.5 offline only; Bedrock adapter is a stub, flag off. Answer call uses native Citations (`search_result` blocks), free text, sentinel `<<INSUFFICIENT_CONTEXT>>`, `max_tokens` 600 and <= 180 words (D3). Two `cache_control` breakpoints behind one `LLMGateway.stream(GatewayRequest)` (D4). SSE events `meta,status,delta,citation,refusal,degraded,error,done`, `: ping` every 15 s (D5). Confidence gate = rerank top score + top1-top6 gap fitted on the golden set, plus the sentinel (D7).
Evaluation: four-arm ladder A0 dense, A1 +hybrid/RRF, A2 +rerank-3-lite, A3 +contextual retrieval (Haiku 5.5, ingest time); Holm m=3; primary metric deterministic evidence-span recall@10; 400 items, >= 80 clusters (D16, R1). Judge gate TPR and TNR >= 0.8 on pooled dev+test over 150 labels (D15, R2). Harness targets `local` and `env`; PR smoke is replay mode at $0 (D17).
Detail: [12](deep-dive/12-ai-system.md), [13](deep-dive/13-evaluation-and-llmops.md). ADRs: ADR-043, ADR-044, ADR-045, ADR-048, ADR-050.

## 12. Observability and spend control
Langfuse Hobby traces/generations/scores with a client-side unit counter; OTel to X-Ray via OTLP/SigV4; CloudWatch EMF <= 10 metrics; JSON logs with trace id; 4 alarms + 2 Budgets; spend ledger = Postgres table in env, exported to the bootstrap S3 bucket at env-down, preflight reads S3, no DynamoDB; hard stop of live LLM calls at $25/month (D24, ADR-051).
Detail: [09](deep-dive/09-observability.md). ADRs: ADR-051.

## 13. Delivery, cost and build order
Dispatch workflows in order bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report, then env-down + sweep; `env-up` failure auto-runs `env-down` unless `keep_on_fail`; TTL = GitHub cron reaper (layer 1) + bootstrap Lambda reaper at TTL+2h (layer 2, conditional on spike) (D25, ADR-052). PR CI on GitHub-hosted runners: lint, mypy, unit, pgvector service container, terraform fmt/validate, tflint, checkov, replay eval smoke (D17). Build order (D26, ADR-053): walking skeleton first (incl. destroy + sweep), phase 0 spikes (S-A1, S-K1, S-C1, S-V1, S-O1, S-D1, S-C2), phases 2-5, 8 lanes (L-INFRA, L-GATEWAY, L-RAG, L-DATA, L-EVAL, L-SAFE, L-OBS, L-UI). v2 ticket plan is retired; tickets are rebuilt from [../epic/plan.md](../epic/plan.md). The build stays paused.
Detail: [14](deep-dive/14-delivery-workflows.md), [11](deep-dive/11-tech-stack.md), [00](deep-dive/00-as-built-baseline.md) (history). ADRs: ADR-052, ADR-053.

### 13.1 Monthly cost (ESTIMATE)
Envelope from D-record: AWS <= ~$30 per demo-month (160 h), < $1 after destroy; LLM + embed alarm $25/month (decision-v3 note under D28, ADR-052). Recomputed for D18 (one task, not three services). Rates from proposal B section 7 (r5b-A1): Fargate ARM $0.0395/h for 1 vCPU / 2 GB, ALB $0.0225/h + ~1 LCU, public IPv4 $0.005/h each.

| Item | $ | Arithmetic (decision) |
|---|---|---|
| Fargate, one task 1 vCPU / 2 GB | 6.3 | 0.0395 x 160 h (D18; same total vCPU/GB as B's three services) |
| ALB | 4.9 | $0.0225 x 160 + ~1 LCU (D22) |
| Public IPv4 (ALB 2 + task 1) | 2.4 | 3 x 0.005 x 160 (D18, D20; B counted 5 with three services = $4.0) |
| RDS db.t4g.micro + 20 GB gp3 | 4.9 | B figure (D19; backups off, no extras, dev 6) |
| CloudFront | 0 | always-free tier; free-plan availability UNCONFIRMED (S-A1) |
| WAF (1 ACL, 2 rules) | 1.8 | B figure (D22, flag on) |
| CloudWatch + X-Ray | ~1.0 | free tiers; span index $0.75/M (D24) |
| S3, Glue, Athena, ECR, SSM, Cognito | ~1.0 | < $1 (D14, D23, D21) |
| **Total** | **~22.3** | 6.3 + 4.9 + 2.4 + 4.9 + 0 + 1.8 + 1.0 + 1.0; under the ~$30 cap; B's three-service figure was ~$24 |
| After destroy (bootstrap) | < $1 | S3 + ECR + Budgets (2 free) |

Not included: `ecs run-task` hours for ingest, migrate and drills (small, TBD, not in decision-v3). At 730 h/month the same stack is ~$90 by B's scaling (ESTIMATE), so never leave it up.

LLM and embed spend per month (outside AWS; ledger in Postgres exported to S3; numbers from proposal B section 7, unchanged by D3 `max_tokens` 600 which only lowers the cap): ~500 demo requests ~$4-6; golden-gen month 1 ~$7 (Opus 5.5 on Batches, 50% off); ladder run ~$1; one full quality run ~$9.5 live (~$5 on Batches); month 1 ~$22; steady month ~$10-15. The $25 alarm holds in month 1 only with one live full run; the gateway hard-stops live calls at $25 (D24) and `eval-run` takes `budget_usd`.
ASSUMPTION: Batch support for Opus 5.5 (carried from B). dev3 (CloudFront) and dev5 (Lambda reaper) stay conditional on their free-plan spikes; if CloudFront is blocked the edge falls back to ALB HTTPS (no CloudFront line, same total otherwise).
