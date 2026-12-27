# FinAdvisor v3 decision record (AWS)
> Ticket keys in this file are the old numbers (before 2026-12-27). Old to new: `context/finadvisor/epic/ticket-renumber.md`.

Workflow wf-20261213-1421-3a8e. Records decisions already made; nothing here reopens one. Base = proposal B (`memory/workflows/wf-20261213-1421-3a8e/proposals/B-production.md`, "B") with the 12 deviations in `proposals/leader-merge.md` ("dev N"). Frame = `design-frame.md`. Evidence tags: r5-Q# = `r5/synthesis.md`, r5b-A# = `r5b/synthesis.md`. UNCONFIRMED items stay open in `arch/` section 6, not here.
Intent: personal learning project, AWS free plan us-east-1, $0 extra, Langfuse Hobby, public corpus, no real clients. GCP services (Cloud Run, Cloud SQL, BigQuery, Identity Platform, GCS, Cloud Armor, Model Armor, Secret Manager) appear below only as superseded history.

## 1. Decisions D1..D28

| D | Decision (one line) | Source |
|---|---|---|
| D1 | Retrieve-first fixed workflow as async functions with per-stage timeouts; no tool loop on the default path; `AGENTIC_FOLLOWUP` (max 2 extra rounds) is a flagged exploratory arm only | B §2 D1; r5-Q1 |
| D2 | Answer Sonnet 5.5; degrade tier Haiku 5.5 (`degraded` event); last tier retrieval-only passages ($0); Opus 5.5 offline only; Bedrock adapter is a stub behind the same interface, flag off | B D2; frame (free plan) |
| D3 | Answer call = native Citations (`search_result` blocks), free text, no `output_config.format`; structured outputs only on aux calls; insufficient-context = leading sentinel `<<INSUFFICIENT_CONTEXT>>`; answer `max_tokens` 600 and prompt asks <= 180 words | B D3; dev 12 (from C) |
| D4 | Two `cache_control` breakpoints (static system; end of compacted history), volatile results after; one `LLMGateway.stream(GatewayRequest)` interface, Anthropic adapter live | B D4 |
| D5 | SSE events `meta,status,delta,citation,refusal,degraded,error,done`; `: ping` every 15 s; ALB idle 300 s; retry only before first token; sentence-gated release | B D5 |
| D6 | Layered in-app guards: Presidio, injection heuristics, spotlighted results, ingest scan + quarantine, output verifiers, PII-out scan; Kong is edge hygiene only; no Model Armor, no Cloud DLP, no ApplyGuardrail on the hot path | B D6; dev 2 |
| D7 | Confidence gate = rerank top score + top1-top6 gap fitted on the golden set, plus the sentinel path; refusal costs $0 LLM | B D7 |
| D8 | Answer cache = Postgres table, exact sha256 key (question, tenant, tier set, acl_version, corpus_epoch, as_of, embed_gen, prompt_version, model), TTL 24 h; hit re-verifies under RLS; no Valkey | B D8 |
| D9 | Per-stage latency and token budget as B §3 (TTFT p50 < 2.0 s, p95 < 3.5 s; retrieval p95 < 600 ms; rerank p95 < 700 ms; full answer p95 < 8 s); LLM mean <= $0.03 | B §3; frame |
| D10 | Skeleton ships S2 (eCFR Part 275); phase 2 adds S3, S4, S1; S5 eval seed only; 3 synthetic firms overlay public docs (tier 1/2/3, jurisdiction US/EU/UK, public docs under tenant `public`, honeytokens per firm) | B D10 |
| D11 | Outbox-first worker (`ingest_jobs`, `outbox`, `SKIP LOCKED`); S3 `bronze/` (immutable, sha256), `silver/`, `quarantine/`; Connector Protocol with 2 implementations | B D11 |
| D12 | Chunks <= 512 tokens with section path; voyage-4 family dim 1024; HNSW m=16, ef_construction=64, ef_search=40; `embedding_generations` + active pointer; partitions deferred; embedding cache (sha256(chunk)+model) and bronze cache in a bootstrap persist bucket so rebuilds embed only misses | B D12; dev 9 (from C) |
| D13 | Bitemporal `valid_range` + `recorded_at`, `as_of` hard filter; RLS FORCE on every table; roles fa_owner, fa_app, fa_worker, fa_eval; erasure ledger + `erase_subject()` + proof row, lands phase 4 | B D13 |
| D14 | Athena + Glue + dbt-athena; gold `corpus_stats`, `eval_results`, `llm_usage`; erasure probe on plain Parquet: erase = rewrite + rebuild gold, assert 0 rows and no S3 key holds the id; Iceberg deferred | B D14 amended by dev 7 (from C) |
| D15 | Judge gate = TPR and TNR >= 0.8 on pooled dev+test over 150 labels; Wilson CI informational; Lee-corrected pass rates; phi reported, not gating | B D15; §3 ruling R2 |
| D16 | Confirmatory arms = four-arm ladder (A0 dense, A1 +hybrid/RRF, A2 +rerank-3-lite, A3 +contextual retrieval), Holm m=3, primary metric deterministic evidence-span recall@10; >= 80 clusters, <= 5 per cluster, 400 items | B D16; §3 ruling R1 |
| D17 | PR CI on GitHub-hosted runners: lint, mypy, unit, pgvector service container, terraform fmt/validate, tflint, checkov, replay eval smoke (40 fixtures, 0 live calls, <= 5 min); prompts Git-canonical, mirrored to Langfuse best-effort; eval harness has targets `local` (runner + service container: PR smoke, retrieval ladder, golden filters) and `env` (live URL: env-up `evals` job); golden set, labels, prompts and reports live in git plus bootstrap S3 | B D17; dev 8 (from C) |
| D18 | ONE ECS service `app`: one Fargate ARM task (1 vCPU / 2 GB) with three containers on localhost: kong (edge only), api, worker (standing outbox relay). Ingest, migrate, eval-probe and drills are `ecs run-task` of the api image. SPA on S3, no frontend task | dev 1 (from A, C), replaces B D18 |
| D19 | RDS PG17 db.t4g.micro single-AZ, private subnets, SG from the task SG only, pgvector 0.8.1, async pool 5, no RDS Proxy; `backup_retention_period=0`, no log exports, no enhanced monitoring | B D19; dev 6 (from C) |
| D20 | VPC 2 public + 2 private (RDS only) subnets; no NAT; S3 gateway endpoint; task SG inbound from ALB only; egress 443 | B D20 |
| D21 | Cognito one pool, admin-created users, immutable `custom:tenant_id` + `custom:role`, managed login + Authorization-code + PKCE; api verifies iss, aud, token_use, exp against cached JWKS; Kong does not verify JWTs | B D21; dev 3 |
| D22 | CloudFront (HTTPS on `*.cloudfront.net`) -> ALB (HTTP, locked by CloudFront prefix list + secret header) -> Kong -> api; SPA on S3 via CloudFront OAC; WAF on CloudFront, flag default on; fallback if CloudFront is blocked: ALB HTTPS with an imported self-signed cert, SPA served by api. Kong is at the inbound edge only; LLM egress goes direct from `llm_gateway` to Anthropic/Voyage | B D22; dev 2, dev 3 |
| D23 | SSM Parameter Store SecureString for keys and DB password, injected by ECS `secrets`, written at env-up, destroyed with env; no Secrets Manager | B D23 |
| D24 | Langfuse Hobby traces/generations/scores with client-side unit counter; OTel to X-Ray via OTLP/SigV4; CloudWatch EMF <= 10 metrics; JSON logs with trace id; 4 alarms + 2 Budgets; spend ledger = Postgres table in env, exported to the bootstrap S3 bucket at env-down, preflight reads S3, no DynamoDB; hard stop of live LLM calls at $25/month | B D24; dev 4 |
| D25 | Dispatch workflows in order bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report, then env-down + sweep; `env-up` failure auto-runs `env-down` unless `keep_on_fail`; TTL = GitHub cron reaper (layer 1) + bootstrap Lambda reaper deleting ECS service/ALB/RDS at TTL+2h (layer 2), only if Lambda/EventBridge pass the free-plan spike; sweep = tagging API + Resource Explorer + direct API checks + aws-nuke dry-run | B §5; dev 5, 10, 11 |
| D26 | Walking skeleton first (incl. destroy + sweep), phase 0 spikes S-A1/S-K1/S-C1/S-V1/S-O1/S-D1/S-C2, phases 2-5, 8 parallel lanes (L-INFRA, L-GATEWAY, L-RAG, L-DATA, L-EVAL, L-SAFE, L-OBS, L-UI); human labelling is the longest serial item | B §6; r5-Q6 |
| D27 | One cell `use1-a`; keys carry `cell_id`, `tenants.home_cell`; principal middleware returns 421 on mismatch; signed directory = static signed JSON in repo; no tenant-move runtime, no multi-login | B D27; frame |
| D28 | Outbox contract for a later Kafka lane: UUIDv7 `event_id`, `(aggregate_id, aggregate_seq)` order, at-least-once, JSON-Schema per event type, no text payloads, partition key `tenant_id:aggregate_id`, relay reads `xmin < pg_snapshot_xmin(pg_current_snapshot())` | B D28; frame |

Cost envelope kept from B §7 (recompute with one task, see section 4 ADR-052): AWS <= ~$30 per demo-month (160 h), < $1 after destroy; LLM + embed alarm $25/month.

## 2. r5 / r5b verdicts

Status: applied (A), applied with variation (A*), rejected (R). All r5 "keep" rows are A: the decision stands, with its GCP service replaced per ADR-040..053 (e.g. ADR-002, 004, 007, 009, 015, 016 default off, 026, 027, 028, 035, 036, 038 are carried).

### r5 change / cut verdicts (r5 summary table and Q1-Q6)
| Verdict row | Status | Reason |
|---|---|---|
| ADR-001 change: refresh as-built baseline | A | Rule kept; refresh is a doc task in the arch rewrite |
| ADR-003 change: defer LIST partitions | A | D12; RLS + tenant_id index first, 2.5k chunks |
| ADR-005 change: in-process client, tier degrade, no Priority Tier | A | D2, D4 |
| ADR-005 optional Vertex second route | R | GCP route; free plan; frame decided no second vendor route |
| ADR-006 change: Sonnet 5.5 / Haiku 5.5 / Opus offline, redo cost budget | A | D2, D9 |
| ADR-008 change: insufficient-context path beside score gate | A | D3, D7 |
| ADR-008 Cohere Rerank 4 Fast exploratory arm | R | New data processor under ADR-038; rerank-3-lite is the default and A2 arm |
| ADR-017 change: deterministic PR gate until judge calibrated | A | D17; replay smoke at $0 |
| ADR-018 keep + fix tracing first (E0-T8); Git canonical prompts | A* | D17, D24; X-Ray/CloudWatch added |
| ADR-025 cut as live ADR | A | Retired by ADR-053 |
| ADR-029 change: ledger + simple proof row, no cross-system attestation | A | D13; canary drill and ledger replay deferred (ADR-047) |
| ADR-030 change: simple proof row, no signed receipts | A | D13, D14 |
| ADR-034 change: dbt tests as contracts + one quarantine table, no UI, reconciliation later | A | D11, D14 |
| ADR-037 change: ~250 drafted items, 150 spans, ~150 judge labels, ~10-11 h | A* | Frame sets ~400 items and 150 labels; hours target kept (ADR-050) |
| ADR-037 judge gate TPR/TNR >= 0.8 instead of rho^2 >= 0.4 | A | Ruling R2 |
| ADR-039: Model Armor chat-only behind flag | R | GCP service; Presidio in-app (D6) |
| Q1 native Citations, structured outputs only on aux calls | A | D3 |
| Q1 cut Priority Tier assumption; retry only before first token | A | D5 |
| Q3 add offline NLI/AutoAIS citation metric | A* | Offline report metric only, never hot path |
| Q3 demo compliance floor (informational, standing disclaimer, no personalised advice) | A | Frame: no real clients, not an authorised firm |
| Q5 Kong DB-less single container | A | D18, D22 |
| Q5 Kafka outbox-first lighter variant | A | D11, D28; Kafka runtime = later lane |
| Q5 drop Dagster | A | Frame; dbt + bronze/silver/gold kept |
| Q5 cells: one region, cell-ready keys | A | D27 |
| Q5 pull security baseline forward (ADR-002/004/010) | A | Real JWT, RLS on all tables, private DB, no public invoker; skeleton |
| Q6 walking skeleton, lanes, fewer larger tickets | A | D26 |
| deep-dive 04#4.13 / 04-1#4.14 / 06#6.2 / 07#7.1 changes (citations_delta, mid-stream error, 529) | A | D3, D5, section 3 failure table of B |
| Stale deep-dive 00#0..14 and 11 "As built" refresh | A | Replaced by v3 deep-dives (ADR-001 rule kept) |
| Scope Qs 1-8 | A | Answered by frame/intent: Q1 yes, Q2 outbox-first, Q3 no Dagster, Q4 single container, Q5 lighter, Q6 yes, Q7 one region, Q8 no Vertex |

### r5b decisions table (A1-A8)
| r5b recommendation | Status | Reason |
|---|---|---|
| Free plan for infra + Anthropic API route | A | Frame |
| ECS Fargate ARM behind ALB | A* | One service, three containers (dev 1) |
| RDS PG17 db.t4g.micro + pgvector 0.8.1 | A | D19 |
| Aurora Serverless v2 | R | Free plan = express only (IAM-only, 1 GB) |
| Cognito one pool + tenant claim | A | D21 |
| Athena + Glue + dbt-athena | A | D14 |
| Redshift Serverless | R | Unavailable on free plan |
| Anthropic API direct; Bedrock global profile | A / R | API direct applied (D2); Bedrock live route rejected: cross-Region, likely blocked, paid plan; adapter stub only |
| Presidio in-app (replaces Cloud DLP) | A | D6 |
| Bedrock ApplyGuardrail optional layer | R | Off hot path; streaming unconfirmed |
| Kong 3.9.5 DB-less plain proxy on the Anthropic /v1/messages route | A* | Kong at inbound edge only; LLM egress direct (dev 2) |
| Kong ai-proxy spike / Kong 3.10+ licence | R | OSS plugins only; ai-* drop cache_control and citations (r5b-A4) |
| Corpus S1-S5 | A | D10 |
| Golden set ~400 / 150 verified / 150 labels, ~10-11 h | A | D15, D16 |
| Langfuse Hobby + OTel SigV4 to X-Ray + CloudWatch + Budgets | A | D24 |
| Bootstrap kept + env stack created/destroyed, S3 lockfile | A | D25 |
| Iceberg time travel as BigQuery-probe replacement | R | Plain Parquet rewrite + gold rebuild (dev 7) |
| Post-destroy sweep: tagging + Resource Explorer + aws-nuke dry-run + next-day Cost Explorer | A | D25 |
| "For designer": judge gate conflict | A | Ruling R2 |
| "For designer": arm-set conflict, cluster floor 40 vs 80 | A | Ruling R1; floor 80 |
| Scope Qs 1-3: free plan, us-east-1, Langfuse Hobby | A | Frame |
| Boss ruling 1: cross-vendor judge on public + synthetic items | A | Frame; informational audit on ~50 items, free-tier provider or skipped |

## 3. Rulings (binding)

- R1 Arm set. The ADR-037 confirmatory arm set is the A6 four arms: A0 dense-only with section-path prefix, A1 +hybrid FTS/RRF, A2 +rerank-3-lite, A3 +LLM contextual retrieval (Haiku 5.5, ingest-time). Three adjacent paired contrasts, Holm m=3, primary metric deterministic evidence-span recall@10. The four ADR-037 arms (contextual vs prefix, voyage-context-4 vs plain, rerank-3 vs lite, structured lookup vs table chunks) become exploratory arms in the same harness and cannot enter the default pipeline alone. Cluster floor is >= 80 clusters at <= 5 items per cluster (400 items); ADR-037's 40-cluster floor (200 items) is superseded. Source: r5b "For designer"; B §4.
- R2 Judge gate. The judge gate is A6 TPR and TNR >= 0.8 (point estimates) on pooled dev+test over 150 human labels, in place of ADR-037 rho^2 >= 0.4. Wilson CI is reported, informational; every reported pass rate is Lee-corrected; phi is reported, not gating. Labelling budget ~10-11 h replaces 39-56 h. Calibration waits for ~150 system outputs (after the skeleton and phase 2); the PR gate stays deterministic until then. Source: r5-Q4; r5b-A6; B §4 (at balanced classes TPR=TNR=0.8 gives phi^2 = 0.36, so the two bars are near-equal; the cost, not the strictness, was the conflict).
- R3 ADR-037 private publisher items (497K private bucket, KIDs, ADV) are dropped from v3; the cross-vendor judge audit covers public + synthetic items only (boss ruling 1).
- R4 Kong is at the inbound edge only; it never proxies `/v1/messages`. No ai-* or Enterprise plugins. Kong 3.9.5 (bump from the 3.9.4 in E2-T5). Source: dev 2.
- R5 Money: the free option wins every tie; nothing paid beyond the AWS free plan and Langfuse Hobby; no plan upgrade, no Bedrock live route.

## 4. ADR-040+ list

ADR text goes to `arch/decision-logs.md`, newest first. "Supersedes" = v2 ADR replaced in whole or in part; v2 GCP text stays as history.

| ADR | Title | Decision | Supersedes |
|---|---|---|---|
| ADR-040 | AWS target platform on the free plan | us-east-1; Terraform; one ECS service `app` (1 vCPU/2 GB task: kong, api, worker); RDS PG17 + pgvector 0.8.1 private; VPC without NAT; SSM SecureString; Cloud Run, Cloud SQL, GCS, Secret Manager, Direct VPC egress retired | ADR-019, ADR-024 |
| ADR-041 | Edge: CloudFront, ALB, Kong OSS at the edge | CloudFront -> ALB (prefix list + secret header) -> Kong 3.9.5 DB-less (strip ids, rate limit, size limit, corr-id, no-buffer SSE); WAF flag on; self-signed ALB fallback; LLM egress direct, not through Kong; audit via CloudWatch/S3, not Cloud Logging/BigQuery | ADR-011 (scope), ADR-012, ADR-023 |
| ADR-042 | Identity: Cognito one pool with tenant claim | Cognito, `custom:tenant_id`/`custom:role`, PKCE, api-side JWT verify, no multi-login; Identity Platform retired | ADR-010, ADR-032 |
| ADR-043 | LLM gateway, models and fallback | In-process `llm_gateway`; Sonnet 5.5 answer, Haiku 5.5 degrade, retrieval-only last tier, Opus 5.5 offline; two cache breakpoints; Bedrock stub flag-off; no Vertex, no Priority Tier; $25 hard stop | ADR-005, ADR-006 |
| ADR-044 | Answer contract, streaming and verifiers | Native Citations on the answer call; sentinel for insufficient context; sentence-gated SSE with 8 event types; citation + numeric verifiers bound to citation ranges; max_tokens 600, <= 180 words; retry before first token only | ADR-007 (loop), ADR-008 (gate), ADR-009 (verifier binding) |
| ADR-045 | Guardrails on AWS | Presidio in-app, injection heuristics, spotlighting, ingest scan, PII-out scan; no Cloud DLP, Model Armor or hot-path ApplyGuardrail | ADR-009 (GCP parts), ADR-036 (Cloud DLP/Model Armor parts), ADR-039 (Model Armor item) |
| ADR-046 | Data platform: outbox, S3 layers, Athena, dbt | Postgres outbox + `worker`; S3 bronze/silver/quarantine; Athena + Glue + dbt-athena; Dagster, BigQuery dropped; dbt tests as contracts; embedding and bronze cache; Kafka runtime deferred with the D28 outbox contract | ADR-013 (runtime), ADR-014, ADR-034 (reconciliation, UI) |
| ADR-047 | Erasure, lighter variant | Append-only `erasure_ledger`, `erase_subject()`, simple `erasure_proof` row; Parquet rewrite + gold rebuild probe (no Iceberg, no BigQuery time travel); no signed receipts, no canary drill, no ledger replay in v3 | ADR-029, ADR-030 |
| ADR-048 | Answer cache in Postgres | Exact key, 24 h TTL, hit re-verifies under RLS; no Valkey/ElastiCache | ADR-015 (store only; key kept) |
| ADR-049 | Tenancy, one cell, cell-ready keys | RLS FORCE on all tables, four roles; one cell `use1-a`, `cell_id` keys, 421 on mismatch, static signed directory; partitions deferred; cells runtime, tenant move deferred | ADR-003, ADR-031, ADR-033 (runtimes) |
| ADR-050 | Evaluation: four-arm ladder, judge gate, harness | Rulings R1-R3; 400 items, >= 80 clusters; `local` and `env` eval targets; replay-mode PR smoke at $0; Git-canonical prompts and eval data; versioned report | ADR-037, ADR-017 (gate) |
| ADR-051 | Observability and spend control on AWS | Langfuse Hobby + OTel to X-Ray + CloudWatch EMF, 4 alarms, 2 Budgets; Postgres spend ledger exported to bootstrap S3 at env-down; no DynamoDB | ADR-018 (GCP parts) |
| ADR-052 | Delivery: dispatch workflows, TTL, destroy and sweep | Order bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report; env-down + sweep; failure auto-down; two-layer TTL reaper (Lambda layer conditional on spike); RDS backups off; build <= 60 min, destroy <= 25 min, 0 env-tagged and 0 untagged billable resources | ADR-020, ADR-021 |
| ADR-053 | Build order: walking skeleton and lanes | Skeleton incl. destroy + sweep, phase 0 spikes, phases 2-5, 8 lanes, human labelling as critical serial item; v2 ticket plan retired | ADR-025 |

Range: ADR-040..ADR-053 (14 ADRs). Not superseded and carried unchanged: ADR-001 (doc refresh), 002, 004, 016, 026, 027, 028, 035, 038.
