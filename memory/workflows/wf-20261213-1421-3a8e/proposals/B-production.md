# Proposal B: Production-fidelity FinAdvisor v3 (AWS free plan, $0 extra)

Lens: PRODUCTION FIDELITY / LEARNING VALUE. Author: architect (sage worker), workflow wf-20261213-1421-3a8e, step design.
Evidence base: r5b/synthesis.md (A1-A8, "For designer"), r5/synthesis.md (Q1-Q7), design-frame.md. Labels: ESTIMATE = my arithmetic on cited rates; UNCONFIRMED = no official page read; ASSUMPTION = my choice where inputs are silent.

## 1. Shape of the system

One AWS region (us-east-1), one cell, built from nothing by dispatch workflows and destroyed by one. Browser SPA (S3 + CloudFront) calls `/v1/*` through CloudFront (free HTTPS, `*.cloudfront.net`, no domain) to an ALB, then Kong 3.9.5 (DB-less, OSS plugins only: header strip, rate limit, size limit, correlation-id, no-buffer SSE), then the `api` ECS Fargate ARM service. The api is a fixed retrieve-first pipeline (guard-in, exact cache, hybrid pgvector+FTS+RRF, Voyage rerank, confidence gate, one streamed Sonnet 5.5 call with native Citations, deterministic citation and numeric verifiers). Every model call goes through ONE in-process `llm_gateway` module (the production "LLM gateway layer"): provider adapters, `cache_control` placement, retry and tier degrade, concurrency and token-rate limiting, cost metering, a hard monthly budget guard, record/replay cassettes for $0 CI, and Langfuse generation tracing. Data lives in RDS PG17 + pgvector 0.8.1 (private subnets, RLS, bitemporal), S3 bronze/silver/quarantine, Athena/Glue/dbt for the warehouse. A `worker` task runs the Postgres outbox relay and ingest. Evaluation is a first-class loop: a synthetic golden set, a calibrated judge, a paired cluster-level ablation ladder, per-PR replay smoke at $0, and a versioned eval report. Delivery is `env-up` (ordered reusable workflows) and `env-down` + `sweep` (destroy, then prove zero billable crumbs), with a bootstrap stack (state, OIDC, Budgets, ECR, eval bucket) that survives.

```
Browser SPA (S3 via CloudFront OAC) --Cognito PKCE--> JWT
  |  /v1/* (SSE)
CloudFront (WAF optional) --custom header + prefix-list--> ALB (idle 300 s)
  --> Kong 3.9.5 DB-less (strip ids, rate-limit, size-limit, corr-id)   [task: public subnet, SG from ALB only]
  --> api (FastAPI, ECS Fargate ARM 0.5vCPU/1GB)                         [SG from Kong only]
        guard_in -> cache -> embed || fts -> hybrid SQL -> rerank -> gate -> llm_gateway -> verifiers -> SSE
        |-> RDS PG17 (private subnets, RLS, pgvector HNSW, outbox, answer_cache, llm_ledger)
        |-> Voyage (embed, rerank)  |-> Anthropic API (Sonnet 5.5 / Haiku 5.5)  [egress 443 from task public IP, no NAT]
        |-> Langfuse Cloud Hobby (traces/scores/datasets)  |-> OTel -> X-Ray / CloudWatch EMF
  worker (0.25vCPU) : outbox relay (SKIP LOCKED), ingest jobs; run-task: migrate, ingest, dbt, eval, erasure-drill
S3: bronze/ silver/ quarantine/ (env)   Athena+Glue+dbt (gold, Iceberg)   Cognito (1 pool)   SSM SecureString
Bootstrap (kept, <$1/mo): S3 state (use_lockfile) + eval-reports + llm-ledger, GitHub OIDC role, Budgets, ECR repos, env registry
```

## 2. Decisions D1-D28

Evidence tags: r5b-A# = r5b/synthesis.md section; r5-Q# = r5/synthesis.md section. v2 ADR column: K = keep, C = change, S = supersede.

| D | Choice | Why (evidence) | Risk | v2 ADR |
|---|---|---|---|---|
| D1 | Fixed retrieve-first workflow as plain async functions with per-stage timeouts. No tool loop in the default path. Optional `AGENTIC_FOLLOWUP` (max 2 extra retrieval rounds, multi-hop only) behind a flag, exploratory arm only | "single LLM calls with retrieval ... usually enough" (anthropic.com/engineering/building-effective-agents), agentic 2.6x tokens / 5.02 s vs 0.79 s (r5-Q1) | Multi-hop and comparison questions underserved until the flag arm is measured | ADR-007 C (loop 3 -> none; retrieval no longer a tool_result) |
| D2 | Answer Sonnet 5.5; degrade tier Haiku 5.5 (same prompt, `degraded` event); last tier retrieval-only passages ($0). Opus 5.5 offline only (golden gen, judge calibration). Bedrock adapter is a stub behind the same interface, flag off | Models and prices (r5-Q1, pricing page); Bedrock needs cross-Region profile, likely blocked on free plan (r5b-A1, A3) | Haiku 5.5 support for search_result citations UNCONFIRMED (spike S-C1); Anthropic rate tier for a new key UNCONFIRMED | ADR-005 C, ADR-006 C |
| D3 | Answer call: native Citations (`search_result` blocks, `citations.enabled`), free text, NO `output_config.format` (citations + structured output = 400, r5-Q1). Structured outputs only for aux calls (judge, offline verifiers, contextual-retrieval prefix). Insufficient-context path = leading sentinel `<<INSUFFICIENT_CONTEXT>>` | r5-Q1 skeptic claim 2; sufficient-context 2-10% (arXiv 2411.06037, 1 source) | search_result field names and limits UNCONFIRMED; sentinel needs first-chunk buffering | ADR-006/007/009 C |
| D4 | Two explicit `cache_control` breakpoints (static system; end of compacted history). Volatile search_results after both. One `LLMGateway.stream(GatewayRequest)` interface, Anthropic adapter live, Bedrock adapter stub | Explicit cache_control keeps Bedrock route possible (r5b-A3); 512-token min, 5m/1h, read 0.05x (r5-Q1) | Cache write multiplier (1.25x on 5m) not in evidence, UNCONFIRMED; hit rate depends on traffic within 5 min | ADR-005/006 C |
| D5 | SSE events: `meta`, `status`, `delta`, `citation` (from citations_delta, after sentence verify), `refusal`, `degraded`, `error`, `done`; `: ping` every 15 s; ALB idle 300 s; retry only before first token; sentence-gated release | ALB idle default 60 s, max 4000 s, PING does not reset (r5b-A2); SDK does not retry inside a stream (r5-Q1) | CloudFront read timeout / SSE buffering UNCONFIRMED (spike S-A1); sentence gating costs ~350 ms TTFT | 06 §6.2 C |
| D6 | Layered in-app guard pipeline: input cap, Presidio pseudonymize, injection heuristics, spotlighted search_result blocks, ingest scan + quarantine, output verifiers, PII-out scan, footers/disclaimer. Kong only does edge hygiene. No Model Armor, no Cloud DLP, no ApplyGuardrail on the hot path | Kong ai-* need ai-proxy and drop cache_control (r5b-A4); Presidio free, "may not find all" (r5b-A3); ApplyGuardrail streaming UNCONFIRMED | Presidio recall unmeasured for DE/FR; heuristics miss novel injections (measured by ASR set) | ADR-009/036 K, ADR-011 C, Model Armor S |
| D7 | Gate = rerank top score + top1-top6 gap, thresholds fitted on golden set (ROC at refusal precision >= 0.9) + sentinel path; refusal costs $0 LLM | ADR-008 + sufficient-context (r5-Q2) | Thresholds drift when rerank model changes; refit in eval-run | ADR-008 C |
| D8 | Answer cache = Postgres table, exact key sha256(normalized redacted question, tenant, tier set, acl_version, corpus_epoch, as_of, embed_gen, prompt_version, model), TTL 24 h; hit re-fetches cited chunks under RLS and re-runs verifiers | Exact-only (semantic caches ~30% judge mismatch, arXiv 2411.13820, r5-Q2); ElastiCache adds an always-billed node and an ENI for 2 QPS | Cache is lost at destroy (fine); if rate-limit state needs sharing later, Valkey is a lane | ADR-015 K (key), store S (Valkey -> PG) |
| D9 | Per-stage ms and token budget in section 3 | Frame latency/cost numbers | Voyage and Sonnet 5.5 latencies UNCONFIRMED until spikes | deep-dive 02 C |
| D10 | Skeleton ships S2 (eCFR Part 275, committed). Phase 2 adds S3 (EUR-Lex, committed), S4 (legislation.gov.uk, script), S1 (SEC 497K 50-fund sample, script). S5 = eval seed only. Overlay: 3 synthetic firms, each a generated internal manual + fee schedule + product shelf, `tier` 1 public / 2 firm / 3 restricted, `jurisdiction` US/EU/UK; public docs sit under tenant `public`, readable by all | Licences and sizes (r5b-A5); honeytoken strings per firm make leak=0 testable | Synthetic firm docs are LLM-written (Opus batch); S1/S3/S4 sizes unmeasured | ADR-026 K, ADR-036 K |
| D11 | Outbox-first: `ingest_jobs` + `outbox` tables, `worker` polls `FOR UPDATE SKIP LOCKED`. S3 `bronze/` (raw, sha256-keyed, immutable), `silver/` (sectioned JSONL), `quarantine/`. Connector Protocol with 2 implementations (HTTP fetch with declared User-Agent <= 10 req/s; committed-file) | Decided: Postgres outbox now; SEC fair-access (r5b-A5) | Connector framework scope creep; stop at 2 impls | ADR-013 C (Kafka later), ADR-026 K, ADR-034 C |
| D12 | Structure-aware chunks <= 512 tokens with section-path prefix and parent expansion; voyage-4 family query/doc embeddings, dim 1024 (UNCONFIRMED default); HNSW m=16, ef_construction=64, `hnsw.ef_search=40`, iterative scan relaxed (pgvector 0.8, UNCONFIRMED in evidence) because RLS filters post-scan; `embedding_generations` table + active pointer; partitions deferred | pgvector 0.8.1 on RDS PG17.8 (r5b-A2); voyage-4 shared space (r5-Q2); one HNSW fine at 10-50k chunks (r5-Q2) | Fresh envs never need a migration, so blue/green is only exercised by `reindex-drill` | ADR-003 C(defer), ADR-008 K, ADR-035 K |
| D13 | Bitemporal `valid_range` + `recorded_at`, as_of hard filter; RLS FORCE on every table, non-owner role `fa_app`, `set_config('app.tenant', .., true)` per tx; roles fa_owner (migrations), fa_app, fa_worker, fa_eval (read-only). Erasure: append-only `erasure_ledger` + `erase_subject()` over PG, S3 versions, cache; proof row `erasure_proof`. Lands phase 4 | arXiv 2608.09393 as-of (r5-Q2); Q5 lighter variant (r5-Q5) | RLS on chunks only today (r5-Q7); every new table needs the policy + a leak test | ADR-002/027 K, ADR-029/030 C |
| D14 | Athena + Glue Data Catalog + dbt-athena; gold models: `corpus_stats`, `eval_results`, `llm_usage`. Erasure probe on an Iceberg table: DELETE, VACUUM, then `FOR TIMESTAMP AS OF` pre-delete must return 0 rows for the subject. Fallback: S3 versioned delete + proof row | Athena no idle cost, <$1 (r5b A1/A2); Iceberg time travel is the replacement named in r5b "For designer" | Athena Iceberg VACUUM and adapter behaviour UNCONFIRMED (spike S-D1); 10 MB min per query | ADR-014 C (BigQuery -> Athena, Dagster dropped) |
| D15 | Judge gate: TPR and TNR point estimates >= 0.8 on pooled dev+test (150 labels), Wilson CI reported, Lee-corrected pass rates in every report; phi reported, not gating. See section 4 | r5-Q4, r5b-A6; arithmetic in section 4 | Recipe rests on 1 secondary source (WEAK) | ADR-037 C (gate and label count) |
| D16 | Confirmatory arms = brief ladder (baseline dense, +hybrid/RRF, +rerank-3-lite, +contextual retrieval), Holm over 3 adjacent contrasts, primary metric deterministic evidence-span recall@10; ADR-037 four arms become exploratory. >= 80 clusters, <= 5 per cluster, 400 items | Section 4; arXiv 2411.00640 | MDE ~10 pts: small effects stay "inconclusive means off" | ADR-037 C |
| D17 | PR CI: lint, mypy, unit, Postgres+pgvector service container (RLS/leak tests, hybrid SQL), `terraform fmt/validate`, tflint, checkov, replay-mode eval smoke (40 fixture items, committed cassettes + fixed vectors, 0 live calls). Prompts: Git canonical (`prompts/<name>/<hash>.md`), mirrored to Langfuse labels best-effort. Eval report: versioned JSON + Markdown job summary + S3 `evals/<run_id>/` + Langfuse dataset-run scores | r5-Q4 (Git canonical; Hobby prompt access UNCONFIRMED) | Cassettes rot when prompts change; `record` mode is a manual dispatch input | ADR-017 C, ADR-018 K |
| D18 | ECS Fargate ARM: `api` 0.5/1, `kong` 0.25/0.5, `worker` 0.25/0.5, all in public subnets with public IPv4 (no NAT). Jobs = `ecs run-task` of the api image (migrate, ingest, dbt, eval, drills). SPA on S3 + CloudFront (no frontend task) | r5b-A1 rates; ECS Express/App Runner not needed (r5b-A2) | Public IPv4 per task billed ($0.005/h); CloudFront on free plan UNCONFIRMED | ADR-019 C |
| D19 | RDS PG17 db.t4g.micro single-AZ, private subnets, no public IP, SG from api/worker SG only; async pool 5 per task, no RDS Proxy; Alembic via run-task; password random in TF, delivered via SSM | r5b-A1 (RDS $0.016/h; Aurora express is IAM-only, 1 GB, no VPC) | 1 GB RAM micro: HNSW build and dbt temp fine at 2.5k chunks, not at 100k | ADR-019 C |
| D20 | VPC 2 public + 2 private (RDS only) subnets; no NAT; S3 gateway endpoint (free); tasks have inbound only from ALB/Kong SG, egress 443 | NAT ~$33/month (r5b-A2) | Tasks reachable only by SG; a mis-set SG exposes a public IP (checkov + sweep test) | ADR-024 C |
| D21 | Cognito one pool, admin-created users, immutable `custom:tenant_id` + `custom:role` attributes surfaced in the ID token; SPA uses Authorization-code + PKCE. The api verifies iss, aud, token_use, exp against cached JWKS. Kong does not verify JWTs (OSS jwt plugin has no JWKS fetch, UNCONFIRMED) | 10k MAU free; one pool + claim (r5b-A1/A2, bp_user-pool-based-multi-tenancy) | Same-email-in-two-tenants (ADR V5) re-spike S-C2; hosted-UI callback needs HTTPS (CloudFront) | ADR-010 C |
| D22 | CloudFront (HTTPS) -> ALB (HTTP, locked by CloudFront managed prefix list + secret header) -> Kong. WAF: 1 ACL, 1 managed rule set + 1 rate rule, Terraform flag `waf_enabled=true` | $5/ACL + $1/rule prorated ~ $1.8 per 160 h (r5b-A1) | WAF pricing model changes 2027-02-01; if CloudFront is blocked, fallback is ALB HTTPS with an imported self-signed cert | ADR-012 C |
| D23 | SSM Parameter Store SecureString (standard, free) for Anthropic, Voyage, Langfuse keys and DB password; injected by ECS `secrets`; written at `env-up` from GitHub environment secrets; destroyed with env | Secrets Manager $0.40/secret and recovery windows are crumbs (r5b-A1/A8) | Parameters are not rotated; acceptable for demo | ADR-008 sec §8.4 C |
| D24 | Langfuse Hobby: trace + generation + scores per request, client-side unit counter and sampler (50k unit cap, over-limit behaviour unspecified); OTel spans to X-Ray via OTLP/SigV4 (needs Transaction Search); CloudWatch EMF metrics <= 10 names; JSON logs with trace id; 4 alarms + 2 Budgets | r5b-A7 | Python SigV4 OTLP exporter UNCONFIRMED (spike S-O1; fallback ADOT sidecar or logs-only); X-Ray span index $0.75/M | ADR-018 K |
| D25 | Dispatch workflows in section 5 | r5b-A8 | Destroy time depends on CloudFront disable (UNCONFIRMED) | ADR-020/021 C |
| D26 | Walking skeleton first, 6 lanes, section 6 | r5-Q6 | Human labelling is the longest serial item | new |
| D27 | One cell `use1-a`. Keys carry `cell_id` (ULID prefix) and `tenants.home_cell`; principal middleware returns 421 on a mismatch; signed directory is a static signed JSON in repo. No tenant-move runtime, no multi-login | Decided (one region, cell-ready keys) | Retrofitting multi-login later needs an identity model change | ADR-031/032/033 C (runtime deferred) |
| D28 | Outbox contract: UUIDv7 `event_id` (idempotency key), `(aggregate_id, aggregate_seq)` ordering, at-least-once, JSON-Schema per event type in `events/`, no text payloads (ids and hashes), partition key `tenant_id:aggregate_id`, relay reads only rows with `xmin < pg_snapshot_xmin(pg_current_snapshot())` so commit-order gaps cannot reorder | Decided: Kafka later lane | The xmin guard adds relay lag of the longest open tx | ADR-013 C |

## 3. AI request flow, budgets, answer-call shape, failure handling

Latency numbers are budgets (p50 / p95), not measurements. Anything touching Voyage or Sonnet 5.5 latency is UNCONFIRMED until spikes S-V1 and S-C1.

| # | Stage | p50 / p95 ms | Tokens | Failure handling |
|---|---|---|---|---|
| 1 | CloudFront + ALB + Kong (strip identity headers, rate-limit 6 req/min/user, size limit 16 KB, corr-id) | 15 / 40 | 0 | Kong 429 `RATE_LIMITED` with Retry-After; ALB 5xx from unhealthy api -> SPA shows `UNAVAILABLE` |
| 2 | JWT verify (cached JWKS) + principal (tenant, role, tiers, home_cell) | 5 / 15 | 0 | Bad/expired token 401, no DB read; wrong cell 421; JWKS fetch fail -> keep last good keys 1 h |
| 3 | Short tx: insert turn_events seq 0 (ON CONFLICT DO NOTHING on Idempotency-Key), user message | 20 / 60 | 0 | Duplicate key replays stored result; DB down -> 503 `UNAVAILABLE`, nothing else runs |
| 4 | guard_in: size cap, Presidio pseudonymize, injection heuristics, as_of resolve (date parser, else UI chip, else DB current_date) | 40 / 90 | 0 | Presidio exception -> reject with `GUARD_ERROR` (fail closed); heuristic hit -> refusal `POLICY` ($0) |
| 5 | Answer-cache lookup (PG) in parallel with query embed (voyage-4, input_type query) | 10 / 30 cache; 130 / 350 embed | ~40 voyage | Hit -> re-verify, stream stored answer, skip 6-12. Voyage 429/5xx: retry once (200 ms jitter), then FTS-only retrieval with `retrieval_degraded` |
| 6 | Hybrid SQL (HNSW dense leg + FTS leg, RRF k=60, valid_range @> as_of, tier/jurisdiction/tenant via RLS) top 30 | 40 / 150 (req p95 < 600) | 0 | Statement timeout 400 ms -> FTS leg only; both fail -> 503 |
| 7 | rerank-3-lite on 30 candidates -> top 6 | 250 / 600 (req p95 < 700) | ~18k voyage rerank tokens | Timeout 700 ms or 429/5xx -> keep RRF order, `retrieval_degraded` |
| 8 | Confidence gate + parent expansion + staleness (superseded/revoked vs as_of) | 20 / 50 | 0 | Gate fail -> `refusal NO_FIRM_DOCUMENTATION` + escalate offer, $0 LLM, skip 9-12 |
| 9 | llm_gateway: budget guard, concurrency slot (max 8 in flight, 2 s queue), breaker check | 2 / 10 | 0 | Month-to-date ledger >= $25 -> retrieval-only response; queue full -> 429 `BUSY` |
| 10 | Sonnet 5.5 streamed call, time to first text delta | 700 / 1800 (UNCONFIRMED) | in: cached system 1.8k (read 0.05x) + history <= 600 + 6 results ~3.6k + question 100; out cap 700, mean ~450 | Before first token: 429 honour retry-after if <= 1.5 s, 529/5xx one retry at 300 ms then degrade to Haiku 5.5; breaker opens after 5 fails in 30 s for 30 s. After first token: no retry (see below) |
| 11 | Sentence gating: buffer first sentence, citation arrives, verifier passes | 350 / 700 | 0 | Sentinel in first 24 chars -> `refusal INSUFFICIENT_CONTEXT`; sentence fails verifier -> dropped, final `verification: partial` event, never emitted text |
| 12 | Verifiers per sentence: citation (source in retrieved set, chunk re-fetched under RLS, cited_text substring of chunk, as_of valid), numeric gate (every number appears in cited_text), PII-out scan, footers | 10 / 30 per sentence (streamed) | 0 | Any hard fail on a sentence -> drop, count `verifier_fail`; >50% sentences dropped -> replace answer by `refusal UNVERIFIED` |
| 13 | Persist assistant message, turn_events, outbox rows (usage, audit, sampled eval), cache write, ledger append | 25 / 80 (after `done`) | 0 | Tx failure after stream -> log + retry from worker queue; user already served |

Time to first visible answer token: p50 ~ 15+5+20+40+130+40+250+20+2+700+350 = 1,572 ms; p95 ~ 3.2 s (sum of p95s is pessimistic, ~3.5 s; ESTIMATE). Target p50 < 2.0 s, p95 < 3.5 s holds with ~400 ms p50 margin. Full answer p95: + ~450 tokens at ~80 tok/s = 5.6 s, < 8 s.
Mid-stream error (event `error` inside a 200 SSE, e.g. overloaded): emit SSE `error UPSTREAM_INTERRUPTED`, persist partial with `status=interrupted`, no auto retry (SDK does not retry in-stream, r5-Q1), the SPA offers "retry" which re-sends with a new Idempotency-Key; cache write skipped.
Heartbeats: `: ping` every 15 s while waiting (rerank, queue). Idle gaps never exceed 300 s ALB timeout.

Exact answer-call shape (field names UNCONFIRMED until S-C1 reads the search_result spec):
```
stream=true, model=claude-sonnet-5-5, max_tokens=700, no tools, no output_config.format
system=[{type:text, text:<STATIC_POLICY ~1.8k tok: role, refusal policy, cite-every-claim, sentinel rule, disclaimer>,
         cache_control:{type:ephemeral}}]                                  # breakpoint 1 (cross-user, 5 min)
messages=[ ...<=4 prior turns as text, oldest compacted by Haiku summary (async, after turn),
           last history block carries cache_control:{type:ephemeral} ]     # breakpoint 2 (per session)
 + {role:user, content:[
     {type:search_result, source:"fa://chunk/<chunk_id>@<doc_version>", title:"<doc> | <section path>",
      content:[{type:text,text:<chunk>}], citations:{enabled:true}} x6,    # volatile, uncached, spotlighted
     {type:text, text:"<question> (as_of=YYYY-MM-DD, jurisdiction=<>, answer only from the sources)"} ]}
```
Verifier binding: each streamed `citations_delta` of type search_result_location gives source + block range + cited_text; the verifier parses `chunk_id@doc_version` from `source`, requires it in this request's retrieved set (never trust a model-invented id), re-reads the chunk through RLS, and requires normalized `cited_text` to be a substring of that chunk. Numbers in a sentence must appear in the `cited_text` of that sentence's citations (regex numeric gate, normalizing 1,000 / 1.000 / %).
Cost per request (ESTIMATE, $2/$10/MTok, +30% tokenizer already in counts): cached 1.8k x $0.10 = $0.0002; fresh input ~4.3k x $2 = $0.0086; output ~450 x $10 = $0.0045; Haiku history summary ~$0.0001; rerank+embed ~$0.0005. Total ~$0.014; with thinking tokens billed as output (UNCONFIRMED for 5.5) up to ~$0.02. Mean <= $0.03 holds with 2.5x margin. Refusal or cache hit: $0 LLM, ~$0.0003 voyage.

## 4. ADR-037 conflicts

**Judge gate: TPR and TNR point estimates >= 0.8 on pooled dev+test, replacing rho^2 >= 0.4.**
- The two thresholds are nearly the same bar. At balanced classes, TPR = TNR = 0.8 gives phi = (80x80 - 20x20)/(100x100) = 0.60, phi^2 = 0.36; phi^2 >= 0.4 needs phi >= 0.632, i.e. TPR = TNR ~ 0.816. (ARITHMETIC.) The conflict is the label cost (39-56 h vs 10-11 h), not the strictness. Adopt the r5 recipe (r5-Q4, r5b-A6) and report phi alongside.
- Sample: 150 balanced labels, 40-45% dev. Dev alone gives ~32 per class and a Wilson half-width ~10.7 pts, so a hard CI-lower-bound gate would need 31/32 correct; pooled dev+test gives ~64 per class (interval 0.80-0.95 at 0.9; r5-Q4). So the gate is the point estimate, CI informational. To keep it honest in a production sense: every reported pass rate is Lee-corrected (r5b-A6) and the report flags "sign flip" if the corrected delta between arms differs in sign from the raw delta.
- Cross-vendor audit (boss ruling 1): ~50 public/synthetic items judged by a non-Anthropic model; agreement (Cohen kappa >= 0.6) is informational. Which provider at $0 is UNCONFIRMED (a free API tier is the only option that respects the $0 rule). See Questions.
- Judge model: Opus 5.5 for calibration, then Haiku 5.5 judge for sampled online scoring only if it also clears 0.8/0.8 on the same 150 labels; otherwise Sonnet 5.5. Judge is reference-guided, binary, pointwise.
- Timing: judge calibration waits for ~150 system outputs (after the skeleton and phase 2); the PR gate stays deterministic until then.

**Confirmatory arm set: the brief ladder, 4 arms, 3 adjacent paired contrasts, Holm m=3.**
Arms: A0 dense-only with section-path prefix; A1 +hybrid FTS/RRF; A2 +rerank-3-lite; A3 +LLM contextual retrieval (Haiku 5.5, ingest-time). Contrasts: A0->A1, A1->A2, A2->A3. Primary metric: deterministic evidence-span recall@10 per item (no judge needed, no LLM answer call, ~$0 per run except re-embedding). Secondary (descriptive): MRR, gold-version-in-top-5, and on the final pipeline only citation accuracy and faithfulness via the calibrated judge.
Why the ladder, not ADR-037's four: (1) ADR-037 arm 4 (structured lookup for SEC RR facts and KID fee tables) needs KIDs, which the public corpus excludes (r5b-A5: KIDs no open licence); arm 2 relies on voyage-context-4 space compatibility, UNCONFIRMED (r5-Q2); arm 3 (rerank-3 vs lite) is a 1-3 point question at best. (2) The ladder components are the ones this build adds, so each contrast has a plausible effect of 5-15 points and teaches the standard RAG ablation. (3) ADR-037's four stay available as exploratory arms in the same harness (they cannot enter the default pipeline alone, per ADR-037).
Sample size: Connor paired formula (verified: reproduces r5b table n=666 at delta 0.05, pd 0.15, alpha 0.0125). Holm m=3 worst-case alpha 0.05/3 = 0.0167 (z=2.394), power 0.8, pd 0.15 (unmeasured; 30-item pilot first): delta 0.08 needs n = 243 independent items; delta 0.10 needs 154. Clustering by provision/product inflates variance by design effect 1.5-2x SE squared = 2.25-4x, so effective n for 400 items is 100-178: MDE ~ 10 pts (deff 2.25) to ~13 pts (deff 4); with no clustering at n=400 MDE ~ 7 pts. A 5-point confirmatory claim is not reachable at 400 items (agrees with A6 and ADR-037's own concession). Decision rule stays ADR-037's: inconclusive means the component is off by default.
Cluster floor: >= 80 clusters (provision = CFR section, EU article/annex, UK SI provision, or one fund), <= 5 items per cluster, 400 items = 5 x 80; supply is ample (Part 275 alone has dozens of sections, 50 funds, EU/UK provisions: ESTIMATE >= 200 units). Unanswerable items (~15%, ASSUMPTION) are attached to the nearest provision cluster. Slices: >= 30 items per jurisdiction (US 140 / EU 130 / UK 130); smaller slices use exact tests or stay exploratory. Analysis: per-cluster aggregation, exact McNemar and sign-flip permutation, Holm; paired SE (arXiv 2411.00640).
ADR-037 private publisher items (497K private bucket, KIDs, ADV): dropped from v3 (no private bucket in the demo), so the ruling-1 scope note is moot.

## 5. Dispatch workflows (manual `workflow_dispatch`, GitHub-hosted runners, OIDC)

Conventions: every resource tagged `project=finadvisor, env=<env_id>, stack=env`; bootstrap tagged `stack=bootstrap`. State keys `envs/<env_id>/{core,app,edge}.tfstate` in the bootstrap bucket with `use_lockfile` (Terraform >= 1.11). Env registry `registry/<env_id>.json` (created_at, ttl_hours, status) in the bootstrap bucket. Reusable workflows are `workflow_call` so each is also dispatchable alone.

| Order | Workflow | Inputs | Creates | Destroys | Outputs |
|---|---|---|---|---|---|
| 0 | `bootstrap` (applied once by Keshav locally; the workflow only verifies drift with plan) | none | S3 state + evals + ledger bucket (versioned, encrypted), OIDC provider + 3 roles (plan-ro, env-admin, eval-rw), Budgets ($30 80/100%, LLM alarm topic), ECR repos (lifecycle keep 5), registry | none | `bootstrap-outputs.json` |
| 1 | `env-up` (umbrella) | env_id, ttl_hours (default 10), corpus (`skeleton`/`full`), eval_suite (`none`/`smoke`), llm_mode (`live`/`replay`) | calls 1a-1g in order, registers env, arms TTL | on any job failure runs `env-down` | `env-report.json` (URLs, timings, costs so far) |
| 1a | `10-preflight` | env_id | none | none | Fails if registry has env_id, if month-to-date AWS actual > $22 (Budgets API), if LLM ledger MTD >= $20, or if account is within 14 days of its 6-month end |
| 1b | `20-build-images` (parallel with 1c) | git sha | arm64 images api, kong (3.9.5 + kong.yml), worker=api, tags `<sha>` in ECR | none | image digests (skip if tag exists) |
| 1c | `30-core` terraform | env_id | VPC, subnets, SGs, S3 gateway endpoint, RDS (pgvector extension via migrate), env S3 buckets, Cognito pool+client, SSM params from GitHub env secrets, Glue db, Athena workgroup (scan cap 1 GB), log groups pre-created, KMS none | none | `core` outputs |
| 1d | `40-migrate-seed` | env_id | Alembic schema + roles + RLS, 3 firms, 9 Cognito users, honeytokens | none | seed-report |
| 1e | `50-ingest` (run-task) | corpus | bronze/silver/quarantine objects, chunks, embeddings (gen 1), HNSW, dbt run (gold) | none | corpus_stats, quarantine count |
| 1f | `60-app` + edge terraform | env_id, image digests | ECS cluster, 3 services, ALB, listener rules, CloudFront (+WAF), SPA upload to S3, alarms, dashboard | none | URL |
| 1g | `70-smoke` | env_id | none (writes S3 report) | none | health, Cognito login, 5 golden questions through CloudFront, SSE event order, trace present in Langfuse (API read), cross-tenant canary probe = 0 leaks, TTFT |
| 2 | `eval-run` | env_id, suite (`smoke`/`ladder`/`full`/`judge-calib`), arms, budget_usd | Langfuse dataset run, `evals/<run_id>/report.json` | none | eval report (section 3 of D17), gate verdict |
| 3 | `golden-gen` (env-less) | n_candidates (600), batch (true) | candidate JSONL artifact via Message Batches (Opus 5.5 generate, Sonnet closed-book x3, Haiku entailment) | none | `golden-candidates.jsonl` -> Keshav labels -> PR |
| 4 | `reindex-drill` | env_id | generation 2 chunks/embeddings, flip pointer, rollback test | gen 1 after verify | drill-report |
| 5 | `erasure-drill` | env_id, subject | ledger row, purge, Athena probe, proof row | subject data | proof row |
| 6 | `env-down` (dispatch, `workflow_call`, and TTL watchdog by `schedule` every 30 min) | env_id, force | none | see steps below | `down-report.json` |
| 7 | `sweep` (dispatch and called by env-down; plus next-day `cost-check` schedule) | env_id | none | none | `sweep-report.json`, red job on any finding |

`env-down` steps (idempotent, safe to re-run, runs even if up failed): (1) export what must survive to the bootstrap bucket: LLM ledger rows (`llm_ledger`), eval reports, env-report; (2) set ECS desired_count 0 and wait; (3) in parallel: `destroy edge` (CloudFront disable + delete, WAF) and `destroy app` (ALB, services, cluster, alarms); (4) pre-delete S3 object versions and delete markers in env buckets with a CLI loop (do not rely only on `force_destroy`, versioned-object coverage UNCONFIRMED); (5) `destroy core` (RDS with `skip_final_snapshot=true`, `delete_automated_backups=true`, `deletion_protection=false`; Cognito pool; SSM params; log groups; Glue/Athena; VPC); (6) mark registry destroyed; (7) call `sweep`. Time budget ESTIMATE: edge 10-15 min (CloudFront disable, UNCONFIRMED) in parallel with app 4 min, then core 8-10 min = ~20-25 min against the 25 min cap; if over, move RDS delete into the parallel group (RDS does not depend on edge).
`sweep` steps (fail on any hit): (a) Resource Groups Tagging `GetResources` with `env=<env_id>` returns empty; (b) Resource Explorer search for resources with no `project` tag, minus an allowlist (default VPC and its default SG/NACL/subnets, service-linked roles, AWS-managed keys, bootstrap ARNs) must be empty; (c) direct, tag-independent API checks for each billable type: `rds describe-db-instances`, `describe-db-snapshots` (manual and automated), `describe-db-instance-automated-backups`, `ec2 describe-addresses / nat-gateways / volumes / snapshots / network-interfaces / vpc-endpoints (non-S3-gateway)`, `elbv2 describe-load-balancers / target-groups`, `ecs list-clusters`, `cloudfront list-distributions`, `wafv2 list-web-acls`, `logs describe-log-groups` (prefix `/fa/<env_id>` and `/aws/ecs`), `kms list-keys` (only PendingDeletion), `secretsmanager list-secrets --include-planned-deletion`, `route53 list-hosted-zones`, `cognito-idp list-user-pools`, `glue get-databases`, `athena list-work-groups`, `s3 ls` (only bootstrap buckets); (d) `aws-nuke` dry-run with the bootstrap allowlist as an informational report (dry-run default and tag filters UNCONFIRMED, so not blocking in v1); (e) next-day `cost-check` (Cost Explorer `GetCostAndUsage` grouped by tag `env`, ~$0.01 per call) expects only the session-hours line items; Budgets refresh 3x/day, so they are not a detector (r5b-A8). Success = 0 env-tagged, 0 untagged billable.

## 6. Build order

**Walking skeleton (phase 1).** Contents: bootstrap + OIDC; PR CI (E0-T13 in flight) with replay smoke; `env-up` 1a-1g and `env-down` + `sweep` (destroy is in the skeleton, it is a binding requirement); VPC, RDS, Cognito, SSM, S3; api with JWT verify, principal, RLS on all tables, S2 (eCFR 275) ingested, hybrid retrieval (dense + FTS + RRF, no rerank yet), `llm_gateway` v0 (Anthropic adapter, cache_control, one retry, cost meter, cassettes), native-citation answer with citation verifier, SSE, Langfuse trace, one dashboard; Kong 3.9.5 plain proxy (bump from the 3.9.4 in E2-T5); CloudFront + ALB; existing SPA with Cognito login and streamed cited answer; 10-item recorded eval smoke. Excluded: rerank, gate calibration, S1/S3/S4, worker/outbox, Athena, X-Ray, WAF, judge, erasure.
**Phase 0 spikes (days 1-2, parallel, each <= half a day, each blocks one decision):** S-A1 CloudFront on free plan, SSE through it, read timeout 30 s with 15 s pings; S-K1 Kong 3.9.5 SSE no-buffer + which OSS plugins load unlicensed (rate-limiting, request-size-limiting, correlation-id, request-transformer); S-C1 search_result spec, Haiku/Sonnet 5.5 citation support, Sonnet 5.5 TTFT and thinking behaviour, Anthropic rate tier, cache write cost; S-V1 Voyage latency, default dim, free tier; S-O1 OTLP SigV4 to X-Ray from Python; S-D1 Athena Iceberg VACUUM + time travel + dbt-athena; S-C2 Cognito same email two tenants and custom attribute claim.
**Phase 2 quality core:** S3/S4/S1 ingest, rerank, gate, numeric gate, guard pipeline + injection ASR sets, golden-gen, Keshav labelling batch 1 (150 core items), eval harness (paired stats), CI deterministic gate.
**Phase 3 LLMOps loop:** judge calibration (150 labels), ladder run (A0-A3), prompt mirror to Langfuse, online sampling + judge, SLO alarms, budget guard with S3 ledger, `eval-run` workflow, release gates enforced.
**Phase 4 data platform:** worker + outbox relay + connector protocol, dbt/Athena gold, quarantine, erasure ledger + proof + drill, `reindex-drill`, cell-ready keys and 421.
**Phase 5 later lanes:** Kafka relay (D28 contract), Bedrock adapter (needs paid plan), agentic follow-up arm, WAF tuning, ADR-037 exploratory arms.

**Parallel lanes (after skeleton interfaces are frozen: `GatewayRequest/Event`, `Retriever` result schema, SSE contract, eval report schema):**
| Lane | Owns |
|---|---|
| L-INFRA | Terraform bootstrap/core/app/edge, all workflows, Kong image + config, ALB/CloudFront/WAF, sweep |
| L-GATEWAY | `llm_gateway` package: adapters, cache layout, retry/breaker/degrade, budget guard + ledger, cassette record/replay, Langfuse generation spans, SSE mapper |
| L-RAG | schema + RLS + bitemporal, chunking, embeddings + generations, hybrid SQL, rerank, gate, as_of, answer cache |
| L-DATA | connectors, ingest worker, outbox, bronze/silver/quarantine, dbt-athena, erasure, drills |
| L-EVAL | golden-gen, labelling CLI (Langfuse annotation queue for 150 judge labels, CLI for span verify), judge, stats, eval-run, CI gates, report format |
| L-SAFE | guard pipeline, citation and numeric verifiers, injection/PII sets, OWASP map, refusal policy |
| L-OBS | tracing, EMF metrics, alarms, dashboards, SLOs, unit sampler (L-OBS and L-GATEWAY share the span contract) |
| L-UI | SPA auth, SSE client with sentence-gated rendering and citation UI |

**Critical path:** OIDC + CI (E0-T13) -> core/app stacks -> S2 ingest -> `llm_gateway` v0 + hybrid retrieval -> smoke green (skeleton) -> S1/S3/S4 ingest (chunk clusters >= 80) -> golden-gen -> Keshav labels (~6 h span-verify, serial human) -> judge outputs (~150) -> Keshav judge labels (~3-4 h) -> calibration pass -> ladder run -> release gates. The human labelling chain is the longest serial item: schedule the 150-item verify batch right after golden-gen and the judge-label batch right after phase 2. Everything else runs in parallel lanes.

## 7. Cost

AWS per demo-month, 160 h up, us-east-1 (ESTIMATE, rates from r5b-A1):
| Item | $ | Basis |
|---|---|---|
| Fargate (api 0.5/1, kong 0.25/0.5, worker 0.25/0.5) | 6.3 | 0.0395 $/h x 160 |
| ALB | 4.9 | $0.0225/h + ~1 LCU |
| Public IPv4 (ALB 2 + tasks 3) | 4.0 | 5 x $0.005 x 160 |
| RDS db.t4g.micro + 20 GB gp3 | 4.9 | r5b-A1 figure |
| CloudFront | 0 | always-free tier, free-plan availability UNCONFIRMED |
| WAF (1 ACL, 2 rules) | 1.8 | r5b-A1 |
| CloudWatch (logs <5 GB, <= 10 metrics, 4 alarms) + X-Ray | ~1.0 | free tiers; span index $0.75/M |
| S3, Glue, Athena, ECR (bootstrap), SSM, Cognito | ~1.0 | <$1 |
| **Total** | **~$24** | under the ~$30 cap; at 730 h/month the same stack is ~$90 (ESTIMATE), so never leave it up |
| After destroy (bootstrap) | < $1 | S3 + ECR + Budgets (2 free) |

LLM and embed spend per month (outside AWS; app metric and S3 ledger):
| Item | $ | Basis |
|---|---|---|
| Per answered request | 0.014-0.02 | section 3 |
| Per refusal or cache hit | ~0.0003 | voyage only |
| Demo traffic, ~500 requests (30% refusal/cache) | ~$4-6 | ESTIMATE |
| Golden-gen (month 1 only), Batches 50% off: Opus 600 items x ~$0.02 /2 + filters | ~$7 | ESTIMATE; Batch support for Opus 5.5 assumed |
| Ladder run (retrieval-only, re-embed + CR with Haiku) | ~$1 | deterministic metric, no answer calls |
| Full quality run, 400 answers + judge | ~$9.5 live, ~$5 on Batches | 400 x $0.02 + judge $1.2 |
| Month 1 total | ~$22 | demo 5 + golden 7 + ladder 1 + one full run 9.5 |
| Steady month | ~$10-15 | demo + 1 full run |
The $25 alarm holds in month 1 only if the full quality run is limited to one live run; the gateway hard-stops live calls at $25 (retrieval-only mode) and `eval-run` takes `budget_usd`.

## 8. What I deliberately left out

Kafka runtime (only the D28 contract), cells runtime, tenant move, multi-login, Bedrock live route (adapter stub only, needs paid plan), Kong ai-* plugins and Enterprise plugins (they drop cache_control/citations, r5b-A4), Model Armor, Bedrock Guardrails ApplyGuardrail, Cloud DLP equivalent beyond Presidio, ElastiCache/Valkey, Secrets Manager, NAT, Aurora, Redshift, Dagster, RDS Proxy, LIST partitions, semantic cache, HyDE, query decomposition, LLM router and Haiku guard classifier on the hot path (they add ~350 ms each against a 2.0 s TTFT), self-hosted Langfuse, Grafana, signed cross-system deletion attestations and canary drill, reconciliation job, quarantine UI, private publisher items (497K private bucket, KIDs, ADV), Vertex route, DR/multi-AZ database, custom domain and Route 53 zone, any real client data.

## Questions (answer needed, conservative default taken)
1. Cross-vendor judge audit at $0: which non-Anthropic model? ASSUMPTION: a free API tier; if none, skip the audit (informational only).
2. Anthropic API usage tier for a new key may cap at ~50 RPM (UNCONFIRMED); gateway throttles from `anthropic-ratelimit-*` headers; Keshav may need a higher tier deposit (his spend, outside AWS).
3. CloudFront availability on the free plan (S-A1). ASSUMPTION: available; fallback ALB HTTPS with an imported self-signed certificate.

UNCONFIRMED list: search_result field names/limits; Haiku 5.5 citation support; Sonnet 5.5 TTFT and thinking-token billing; cache write multiplier; Voyage latencies, default dim, free tier; pgvector iterative scan flags; CloudFront on free plan, SSE and read timeout; Kong 3.9.5 SSE and OSS plugin load; OTLP SigV4 from Python; Athena Iceberg VACUUM and dbt-athena; CloudFront disable duration; Cost Explorer API charge; free non-Anthropic judge; Anthropic rate tier; ADOT sidecar not needed.
