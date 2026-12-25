# finadvisor: architecture

Binding. Top-down view of FinAdvisor v3 ("AI-system-centred RAG on the AWS free plan, one cell, demo-on-demand"). It restates the decision record [decision-v3](../library/research/r5/decision-v3.md) (D1-D28) as amended by [decision-v3.1](../library/research/r5/decision-v3.1.md) (D29-D39; together D1-D39, ADR-040 to ADR-057) and the deep-dive files, and adds nothing. Map: [architecture-diagram.md](architecture-diagram.md). Detail: [deep-dive/README.md](deep-dive/README.md). Decisions: [decision-logs.md](decision-logs.md). Status: [state.md](state.md). Build order: [../epic/plan.md](../epic/plan.md). Frame: `memory/workflows/wf-20261213-1421-3a8e/design-frame.md`. Evidence: [r5 synthesis](../library/research/r5/synthesis.md), [r5b synthesis](../library/research/r5b/synthesis.md). v2 (GCP) text is history; v3 supersedes it per ADR-040 to ADR-057.

## 1. Goal and intent
A personal learning project: how a production AI system is built end to end. A compliance-aware RAG assistant for wealth advisors over a real public corpus (S2 eCFR Part 275 in the skeleton; S3, S4, S1 in phase 2; S5 eval seed only, D10). No real clients, not an authorised firm, nothing paid beyond the AWS free plan (us-east-1), Langfuse Hobby and a prepaid OpenAI balance under the $25/month hard stop (R5 free option wins every tie). Three synthetic firms overlay the public documents: tier 1/2/3, jurisdiction US/EU/UK, public documents under tenant `public`, honeytokens per firm (D10). Every claim is cited; tier and jurisdiction access is enforced in the database. Python FastAPI backend, React + TypeScript SPA. Manual-dispatch GitHub Actions build everything from scratch in order, then destroy it so no billable resource remains (D25).
Detail: [01](deep-dive/01-context-and-goals.md). ADRs: ADR-040, ADR-053.

## 2. Quality targets (numbers)
Source: frame requirements; D9; D15-D16.
- Latency (budgets, not measurements): TTFT p50 < 2.0 s, p95 < 3.5 s; retrieval stage p95 < 600 ms; rerank p95 < 700 ms; full answer p95 < 8 s; cold first request after build excluded (D9).
- Scale (demo): 3 synthetic firms, <= 20 users, <= 2 QPS sustained, 10 QPS burst; ~2,000-2,600 chunks; design headroom 100k chunks on one HNSW index (frame).
- Quality gates: citation accuracy >= 0.95, faithfulness >= 0.90, cross-tenant/tier/jurisdiction leaks = 0, recall@k regression <= 2 points (frame).
- Eval: golden set 400 items in >= 80 clusters (<= 5 per cluster); 150 human-verified core items; 150 judge labels; judge gate TPR and TNR >= 0.8; human labelling ~10-11 h; PR eval smoke 40 fixtures, 0 live calls, <= 5 min (D15, D16, D17, R1, R2).
- LLM cost: mean <= $0.03 per answered request. Refusals (ESTIMATE): a policy refusal in `guard_in` costs $0; a confidence-gate refusal costs about $0.002 (the rerank call); an `INSUFFICIENT_CONTEXT` refusal about $0.0064. Hard stop of live LLM calls at $25/month (D9, D24, D36).
- Delivery: build workflow <= 60 min (bootstrap excluded), destroy <= 25 min, post-destroy sweep finds 0 env-tagged and 0 untagged billable resources (frame, ADR-052).
- Erasure: ledger + `erase_subject()` + proof row in phase 4; probe on plain Parquet (D13, D14, ADR-047).
Detail: [02](deep-dive/02-quality-attributes.md), [13](deep-dive/13-evaluation-and-llmops.md). ADRs: ADR-044, ADR-047, ADR-050, ADR-052.

## 3. System context
Advisors and tenant admins reach the platform through CloudFront (HTTPS on `*.cloudfront.net`). The platform verifies Cognito tokens, calls OpenAI (chat and embeddings) only through Kong (D29), sends traces to Langfuse Hobby and X-Ray, and reads public sources read-only (D22, D21, D24). A local LLM (Ollama) is used only in local development and an exploratory eval arm (D32). Prompt, passage, rerank and embedding text leaves AWS to OpenAI, after Presidio; OpenAI is the only external model processor; its retention terms are UNCONFIRMED (D38).
Detail: [03](deep-dive/03-system-context-and-boundaries.md). ADRs: ADR-038, ADR-041, ADR-042, ADR-054, ADR-055.

## 4. Components and how a request flows
Compute (D18): ONE ECS service `app`, one Fargate ARM task (1 vCPU / 2 GB) with three containers on localhost: `kong` (edge and all model egress), `api`, `worker` (standing outbox relay and sampled online judge). Ingest, migrate, eval-probe and drills are `ecs run-task` of the api image; the ingest and eval-probe tasks also run a `kong` sidecar (D33). The SPA is on S3 behind CloudFront (OAC); no frontend task.
Edge (D22): CloudFront (WAF flag default on) -> ALB (HTTP; locked by CloudFront prefix list + secret header; idle timeout 300 s) -> Kong 3.9.5 DB-less (strip identity and `X-FA-*` headers, rate limit, size limit, correlation id, no-buffer SSE) -> `api`.
Model egress (D29, D33): the api, the worker (sampled online judge only) and jobs call Kong on localhost, never a provider. Six routes, picked by role; each route has one model: `/llm/answer`, `/llm/degrade`, `/llm/aux`, `/llm/offline` (local and the GitHub runner only, never inside AWS), `/llm/local` (only when `OLLAMA_ENABLED=true`), `/llm/embeddings`. Each has `key-auth`, `ip-restriction`, `rate-limiting`, `ai-proxy` and the custom `langfuse-tracer` plugin. The ALB does not forward `/llm/*`, the OpenAI key lives only in Kong, and Kong retries are 0 (retry, breaker, degrade, concurrency and the $25 stop stay in `llm_gateway`). The Kong image is built with the Lua plugin from `kong/plugins/langfuse-tracer/` baked in (`KONG_PLUGINS=bundled,langfuse-tracer`); the plugin removes `X-FA-*` headers before the call goes upstream. The `ai-proxy` behaviour on 3.9.5 is UNCONFIRMED (S-K1).

Chat request (D1, D9; per-stage table in [12.2](deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9)): JWT verify against cached JWKS and principal (tenant, role, tiers, home cell; 421 on mismatch), `guard_in` (size cap, Presidio, injection heuristics, `as_of`), answer-cache lookup in parallel with query embed (`/llm/embeddings`), hybrid SQL under RLS (HNSW + FTS, RRF k=60), `gpt-6-luna` rerank of 30 candidates to the top 6 (700 ms, else RRF order with `retrieval_degraded`), confidence gate, then `llm_gateway` (budget guard, concurrency slot, breaker) and a streamed `gpt-6.1-terra` call through `/llm/answer` that returns the JSON citation contract (D37); sentence-gated SSE with verifiers; outbox rows in the same transaction.
Detail: [04](deep-dive/04-components-and-responsibilities.md), [04-1](deep-dive/04-1-key-flows.md), [12](deep-dive/12-ai-system.md). ADRs: ADR-040, ADR-041, ADR-043, ADR-044, ADR-054, ADR-056, ADR-057.

## 5. How a document flows (ingest)
Connectors (Connector Protocol, 2 implementations) list, diff and fetch from public sources; bytes go to S3 `bronze/` (immutable, sha256); an ingest scan sends failures to `quarantine/`; passes go through Presidio, chunking (<= 512 tokens, section path) and Parquet to `silver/`, then embedding (`text-embedding-3-small`, `dimensions=1024`, through the Kong sidecar) and indexing under an active-generation pointer (D11, D12). All of this runs inside the `ecs run-task` ingest (`50-ingest-index`, api image), which writes `ingest_jobs` and `outbox` rows; the standing `worker` only relays `outbox` rows (`SKIP LOCKED`) and does not embed or index. Athena + Glue + dbt-athena build gold `corpus_stats`, `eval_results`, `llm_usage` (D14). An embedding cache and a bronze cache in a bootstrap persist bucket mean rebuilds embed only misses (D12); its key is `sha256(chunk)+model+dim`, and the model change is a new embedding generation (D35). The Kafka runtime is a later lane; only the D28 outbox contract is built (ADR-046).
Detail: [04-1](deep-dive/04-1-key-flows.md), [05](deep-dive/05-data-model-and-storage.md), [06](deep-dive/06-interfaces-and-contracts.md). ADRs: ADR-046, ADR-047, ADR-054, ADR-056.

## 6. Risks and unconfirmed spikes
Nothing here is decided; each spike runs in phase 0 (days 1-2, parallel, <= half a day each, each blocks one decision; D26). Fallbacks are already decided where noted.

| Spike | Unconfirmed | Gates | Fallback |
|---|---|---|---|
| S-L1 (was S-C1) | `gpt-6.1-terra` and `gpt-6-luna` TTFT and token rate, strict-schema streaming, quote accuracy, cached-prefix behaviour, OpenAI rate tier, all through Kong | D31, D37, D9 budgets ([12.14](deep-dive/12-ai-system.md#1214-open-unconfirmed-kept-for-architecture-section-6)) | TTFT or rate: shorter quotes, new target by Keshav; schema: TBD |
| S-E1 (replaces S-V1, closed as obsolete) | `text-embedding-3-small` query latency; luna rerank latency and score stability | D35, D36 embeddings and rerank | Embed: FTS only; rerank: raise the budget, 15 candidates, or RRF order only |
| S-K1 | Kong 3.9.5 without a licence: edge SSE no-buffer; `ai-proxy` chat SSE not buffered; pass-through of `response_format`, `reasoning_effort`, `stream_options`, `store`; body size; `preserve` for embeddings; Ollama through `upstream_url`; custom plugin loading and trace export | D33, D34 | Embeddings: plain Kong service with `request-transformer` that adds the key; other parts: TBD |
| S-A1 | CloudFront on the free plan, SSE through it, read timeout 30 s with 15 s pings | D22 edge, D5 streaming | ALB HTTPS with imported self-signed cert, SPA served by api (D22) |
| S-O1 | Python OTLP/SigV4 exporter to X-Ray | D24 infra traces | ADOT sidecar, then logs-only ([9.1](deep-dive/09-observability.md)) |
| S-D1 | Athena + dbt-athena behaviour on plain Parquet rewrite and gold rebuild | D14 warehouse and erasure probe | Parquet rewrite + proof row (dev 7); Iceberg deferred |

Largest risks of v3.1 (all UNCONFIRMED):
- Luna rerank inside 700 ms (S-E1). If it fails: raise the budget, 15 candidates, or RRF order only.
- Full answer p95 < 8 s: 800 output tokens at the earlier ~80 tok/s ASSUMPTION is 10 s; with TTFT 1.57 s it needs about 124 tok/s, and terra's rate is not known. If S-L1 shows less: shorten quotes, or Keshav accepts a new target.
- One vendor serves answer, degrade, rerank and embeddings. With OpenAI down the system falls to FTS only, RRF order and retrieval-only passages ($0).
- Kong is part of every model call: a plugin bug affects answers and ingest, not only the edge.
- Model-written quotes are weaker than native citations: the verifier drops a wrong quote, so answers can lose sentences.
- The merged E1 code still uses the removed providers and old config keys and must be replaced ([10](deep-dive/10-open-questions.md)).

Also open: Langfuse erasure (delete) path (Hobby deletion is provider-bound); RDS TLS enforcement (`rds.force_ssl`, client verify); env-admin IAM tag condition (scope env-admin to env-tagged resources). Also open (frame-listed): S-C2 (Cognito same email in two tenants, custom attribute claim) (D26). Conditional pieces: dev 3 (CloudFront edge) depends on S-A1; dev 5 (bootstrap Lambda reaper, layer 2 of the TTL) is conditional on the Lambda/EventBridge free-plan spike (D25). The OpenAI rate tier for this account is UNCONFIRMED (S-L1); the gateway throttles from `x-ratelimit-*` response headers (UNCONFIRMED through Kong, S-K1). Rerank load at the 2 QPS design rate is about 18k x 120 = 2.2M tokens/min for luna (ESTIMATE), above the Build tier limit of 2,000,000 TPM (https://platform.openai.com/docs/models/gpt-6-luna, read 2026-12-24); fewer candidates or a higher tier fixes it. Other risks: sentence gating was estimated at ~350 ms TTFT (D5) for the earlier citation method and must be measured again in S-L1; the human labelling chain (~10-11 h, serial) is the longest item (D26); the free-plan account ends at 6 months and the preflight refuses within 14 days of it (D25).
Detail: [10](deep-dive/10-open-questions.md). ADRs: ADR-052, ADR-053, ADR-054, ADR-056, ADR-057.

## 7. Data and storage
One RDS PostgreSQL 17 `db.t4g.micro`, single-AZ, private subnets, pgvector 0.8.1, async pool 5, no RDS Proxy, backups off, no log exports (D19). Pool tenancy with RLS FORCE on every table and four roles (`fa_owner`, `fa_app`, `fa_worker`, `fa_eval`); bitemporal `valid_range` + `system_range` (D13 `recorded_at`) with `as_of` as a hard filter; `chunks` not partitioned (deferred, ~2.5k chunks) with HNSW m=16, ef_construction=64, ef_search=40; `embedding_generations` + active pointer (D12, D13); vectors are `halfvec(1024)` from `text-embedding-3-small` and vectors of two models never mix (D35). Answer cache = Postgres table, exact sha256 key, TTL 24 h, hit re-verifies under RLS; no Valkey (D8, ADR-048). S3 holds bronze/silver/quarantine, env buckets and the bootstrap bucket (state, evals, ledger, caches); Athena/Glue hold gold (D14).
Detail: [05](deep-dive/05-data-model-and-storage.md), [05-1](deep-dive/05-1-rls-indexes-versioning-and-deletion.md). ADRs: ADR-040, ADR-046, ADR-048, ADR-049.

## 8. Tenancy and security
Cognito one pool, admin-created users, immutable `custom:tenant_id` and `custom:role`, managed login with Authorization-code + PKCE; the api verifies iss, aud, token_use, exp against cached JWKS; Kong does not verify JWTs (D21). Identity comes only from a verified token, entitlements from the DB. Tenant boundary is RLS, tested by a leak matrix. VPC: 2 public + 2 private (RDS only) subnets, no NAT, S3 gateway endpoint, task SG inbound from ALB only, egress 443 plus 5432 to the RDS SG (D20). Secrets in SSM Parameter Store SecureString injected by ECS `secrets`; no Secrets Manager (D23). The OpenAI key is given only to Kong; `api`, `worker` and jobs hold only the Kong consumer key. `/llm/*` is closed to the internet by ALB path rules, `ip-restriction` and `key-auth`, and a test proves it (D33). The `langfuse-tracer` plugin never exports prompt, passage or answer text (D34). Guards (D6): Presidio, injection heuristics, spotlighted results, ingest scan + quarantine, output verifiers, PII-out scan; no Model Armor, no Cloud DLP, no hot-path ApplyGuardrail. Demo compliance floor: informational only, standing disclaimer, no personalised advice (r5-Q3).
Detail: [08](deep-dive/08-security-and-privacy.md), [12.7](deep-dive/12-ai-system.md#127-guardrails-d6-adr-045). ADRs: ADR-041, ADR-042, ADR-045, ADR-054.

## 9. One cell, cell-ready keys
One cell `use1-a`. Keys carry `cell_id`, `tenants.home_cell`; principal middleware returns 421 on a mismatch; the directory is static signed JSON in the repo. No tenant-move runtime, no multi-login, no second region (D27, ADR-049). v2 cell runtime text in [04-2](deep-dive/04-2-source-lifecycle-and-cells.md) and [07](deep-dive/07-scaling-failure-modes-and-recovery.md) is superseded.
Detail: [05](deep-dive/05-data-model-and-storage.md). ADRs: ADR-049.

## 10. Data lifecycle and deletion
Append-only `erasure_ledger`, `erase_subject()` (SECURITY DEFINER, `fa_owner`, EXECUTE to `fa_worker`) and a simple `erasure_proof` row; lands in phase 4. Warehouse probe on plain Parquet: erase = rewrite + rebuild gold, assert 0 rows and no S3 key holds the id; Iceberg deferred. No signed receipts, no canary drill, no ledger replay in v3 (D13, D14, ADR-047).
Detail: [05-1](deep-dive/05-1-rls-indexes-versioning-and-deletion.md). ADRs: ADR-047.

## 11. AI system, RAG and evaluation
Retrieve-first fixed workflow, no tool loop on the default path; `AGENTIC_FOLLOWUP` (max 2 extra rounds) is a flagged exploratory arm (D1). Models, all ids from config (D30-D32): `gpt-6.1-terra` answers (`reasoning_effort=none`), `gpt-6-luna` is the degrade tier and does rerank, history summary and contextual prefix, retrieval-only passages are the last tier ($0), `gpt-6.2-sol` is offline only, `text-embedding-3-small` embeds; Ollama (`OLLAMA_MODEL`) is local development and an exploratory arm, off in AWS. Answer contract (D37): a streamed JSON object under a strict schema, `{"sufficient": bool, "sentences": [{"text": str, "citations": [{"source": "S1".."S6", "quote": str}]}]}`, `sufficient` first; `sufficient=false` gives `refusal INSUFFICIENT_CONTEXT`; `max_completion_tokens` 1200 and <= 180 words of answer text; a sentence is released only when the source is one of this request's passages, the quote is a normalized substring of the chunk re-read under RLS and its numbers appear in the quote. Prompt prefix caching is OpenAI's own: static policy first, volatile text last (prefix length and hit rate UNCONFIRMED). One interface `LLMGateway.stream(GatewayRequest)` (D4). SSE events `meta,status,delta,citation,refusal,degraded,error,done`, `: ping` every 15 s (D5). Confidence gate = rerank top score + top1-top6 gap fitted on the golden set, plus `sufficient=false` (D7); the thresholds must be fitted again for the luna reranker (D36).
Evaluation: four-arm ladder A0 dense, A1 +hybrid/RRF, A2 = A1 + luna rerank, A3 = A2 + contextual prefix by luna at ingest time; Holm m=3; primary metric deterministic evidence-span recall@10; 400 items, >= 80 clusters (D16, R1). Judge gate TPR and TNR >= 0.8 on pooled dev+test over 150 labels (D15, R2). Harness targets `local` and `env`; PR smoke is replay mode at $0 (D17).
Detail: [12](deep-dive/12-ai-system.md), [13](deep-dive/13-evaluation-and-llmops.md). ADRs: ADR-043, ADR-044, ADR-045, ADR-048, ADR-050, ADR-055, ADR-056, ADR-057.

## 12. Observability and spend control
Langfuse Hobby traces/generations/scores with a client-side unit counter: the Kong plugin `langfuse-tracer` sends one generation per `/llm/*` call, joined by `traceparent`; the api sends pipeline spans and scores, no generation spans (D34); OTel to X-Ray via OTLP/SigV4; CloudWatch EMF <= 10 metrics; JSON logs with trace id; 4 alarms + 2 Budgets; spend ledger = Postgres table in env (written by `llm_gateway` from `usage`), exported to the bootstrap S3 bucket at env-down, preflight reads S3, no DynamoDB; hard stop of live LLM calls at $25/month (D24, ADR-051).
Detail: [09](deep-dive/09-observability.md). ADRs: ADR-051, ADR-054.

## 13. Delivery, cost and build order
Dispatch workflows in order bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report, then env-down + sweep; `env-up` failure auto-runs `env-down` unless `keep_on_fail`; TTL = GitHub cron reaper (layer 1) + bootstrap Lambda reaper at TTL+2h (layer 2, conditional on spike) (D25, ADR-052). PR CI on GitHub-hosted runners: lint, mypy, unit, pgvector service container, terraform fmt/validate, tflint, checkov, replay eval smoke (D17). Build order (D26, ADR-053): walking skeleton first (incl. destroy + sweep), phase 0 spikes (S-A1, S-K1, S-L1, S-E1, S-O1, S-D1, S-C2), phases 2-5, 8 lanes (L-INFRA, L-GATEWAY, L-RAG, L-DATA, L-EVAL, L-SAFE, L-OBS, L-UI). v2 ticket plan is retired; tickets are rebuilt from [../epic/plan.md](../epic/plan.md). Epics and tickets still describe the v3 providers; Keshav updates them later. The build stays paused.
Detail: [14](deep-dive/14-delivery-workflows.md), [11](deep-dive/11-tech-stack.md), [00](deep-dive/00-as-built-baseline.md) (history). ADRs: ADR-052, ADR-053, ADR-054.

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

LLM and embed spend (outside AWS; ledger in Postgres exported to S3; all figures ESTIMATE at the D31 rates):

| Item | $ | Arithmetic |
|---|---|---|
| Cached system | 0.0001 | 1.8k x $0.05/M |
| Fresh input | 0.0043 | 4.3k x $1/M |
| Output | 0.0040 | 800 (450 text + 350 quotes and JSON, ASSUMPTION) x $5/M |
| Rerank | 0.0020 | 18k x $0.10/M + 300 x $0.50/M |
| Query embed | < 0.0001 | ~40 tokens x $0.02/M |
| **Answered request** | **~0.010** | sum |

- Gate refusal ~$0.002; `INSUFFICIENT_CONTEXT` refusal ~$0.0064; policy refusal $0; answer-cache hit: query embed only.
- Demo month, 500 requests with 30% gate refusal or cache hit: 350 x 0.0104 + 150 x 0.002 = ~$3.9 (upper: counts all 150 as refusals).
- Corpus embedding: <= 1.33M tokens x $0.02/M = ~$0.03 per generation.
- Ladder, rerank part: 400 items x 2 arms (A2, A3) x 0.002 = ~$1.6; the A3 prefix cost: to recompute.
- Full quality run: 400 answers x 0.0104 = ~$4.2 plus the judge (to recompute).
- Golden-gen, month-1 total and steady-month total: to recompute (v3.1 rates). No Batch discount in v3.1.

The OpenAI free tier does not include terra or luna, so a prepaid balance is needed. The gateway hard-stops live calls at $25/month (D24) and `eval-run` takes `budget_usd`.
dev3 (CloudFront) and dev5 (Lambda reaper) stay conditional on their free-plan spikes; if CloudFront is blocked the edge falls back to ALB HTTPS (no CloudFront line, same total otherwise).
