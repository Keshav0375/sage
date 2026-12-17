# Proposal A: FinAdvisor v3, lens SIMPLEST THAT HOLDS / SPEED TO SHIP

workflow: wf-20261213-1421-3a8e  step: design  attempt: 1. Architect A. Date 2026-12-13.
Inputs: design-frame.md; r5b/synthesis.md (cited "r5b Ax"); r5/synthesis.md (cited "r5 Qx"); r5/Q1-anthropic-docs.md ("Q1 docs"); arch/decision-logs.md (v2 ADRs); FinAdvisor origin/main f3a4ede.
Labels: UNCONFIRMED = not on an official page in the evidence. ASSUMPTION = my choice where inputs are silent (also listed under Questions). ESTIMATE = arithmetic on cited rates.

## 1. Shape of the system

One ECS Fargate ARM service runs one task with three containers that share localhost: `kong` (3.9.5 DB-less, edge only), `api` (FastAPI, which also serves the built Vite SPA as static files) and `worker` (outbox loop); `api` and `worker` share one image. An ALB with an HTTPS listener fronts the task. RDS PostgreSQL 17 db.t4g.micro with pgvector 0.8.1 sits in private subnets and holds everything transactional: corpus, chunks, embeddings (HNSW), RLS tenancy, bitemporal ranges, outbox, answer cache, erasure ledger. S3 holds bronze/silver/quarantine and the event export; Athena + Glue + dbt-athena (run from the GitHub runner) is the warehouse. Cognito (one pool, tenant as a group) issues JWTs. The AI path is a fixed retrieve-first workflow with no tool loop: Presidio scan, a parallel Haiku 5.5 guard, Voyage embed, one hybrid SQL (HNSW + tsvector + RRF) under RLS, Voyage rerank, a score gate, one streamed Sonnet 5.5 call with native citations on plain-text document blocks, then deterministic citation and numeric verifiers. Langfuse Cloud Hobby gets LLM traces; the same OTel provider exports to X-Ray; CloudWatch EMF metrics drive alarms. The corpus is a committed snapshot, so every build is reproducible. Five GitHub workflows (`images`, `env-up`, `eval-run`, `env-down` + `env-sweep`, `env-reaper`) build from scratch and destroy to zero. The bootstrap stack (state, OIDC, ECR, SSM keys, Budgets) stays at under $0.25/month. About 37 work items replace the 291 open v2 tickets (ESTIMATE).

```
Browser --HTTPS--> ALB(:443, self-signed cert, idle 300 s) --> [task: kong:8000 -> api:8080 | worker]
api/worker --(public IP, SG egress 443)--> Anthropic API, Voyage, Langfuse, ECR, SSM, CloudWatch, X-Ray
api/worker --5432 (SG to SG)--> RDS PG17 micro (private subnets)     worker --> S3 (bronze/silver/events)
GitHub runner: terraform, dbt-athena -> Athena/Glue/S3;   ECS RunTask (same task def): migrate, ingest, eval
```

## 2. Decisions D1-D28

| D | Choice | Why (evidence) | Risk | v2 ADR |
|---|---|---|---|---|
| D1 | Fixed workflow, no tool loop on the hot path. A bounded loop exists only as a later ablation arm (not built in v3). The as-built `agent/tools/*` loop is retired | "a single LLM call with retrieval and examples is enough" (building-effective-agents, Q1 docs Q5); agentic runs cost 2.6x tokens and 5.02 s vs 0.79 s (r5 Q1) | Comparison questions may need two retrievals: handled by k=8 and the insufficient-context path | ADR-007 keep; supersedes the as-built orchestrator loop |
| D2 | Answer: `claude-sonnet-5-5`. Aux guard: `claude-haiku-5-5`. Offline (golden-set drafts): `claude-opus-5-5` via Batch. Fallback chain: SDK retry x2 before first token, then Haiku 5.5 with a "degraded" banner, then a $0 sources-only reply. No Bedrock adapter is built (flag reserved) | Prices and ids (Q1 docs Q1); SDK retries 2x, no stream retry, Priority Tier legacy and excludes 5.5 (Q1 docs Q7); Bedrock needs cross-Region profiles, likely blocked on the free plan (r5b A1, A3) | One vendor: an Anthropic-wide outage gives sources-only answers | ADR-005 change; ADR-006 change |
| D3 | Native Citations on one **plain-text `document` block per chunk** (`citations.enabled=true` on all), free-text answer. Structured outputs (`output_config.format`) only on the guard and the judge. Verifiers bind to `char_location` ranges: `cited_text == chunk.text[start:end]`, chunk in the allowed set, every number in a sentence appears in that sentence's cited text | Per-chunk plain-text docs are the documented way to cite RAG chunks; citations + `output_config.format` returns 400 (Q1 docs Q4, r5 skeptic claim 2). search_result blocks are NOT used: their spec is UNCONFIRMED (r5 open gaps) | `document.context`/`title` field behaviour UNCONFIRMED; the verifier is exact-match, so paraphrase claims without a quote count as uncited | ADR-009 change (verifier moves from custom ids to char ranges); deep-dive 04-1 change |
| D4 | Explicit breakpoints only (no top-level automatic caching), so a Bedrock adapter could drop in: BP1 end of `system` (ttl 1h), BP2 last history message (5m) when history >= 512 tokens. Retrieved chunks are never cached. One `LLMClient.stream(request)` interface | 512-token minimum, 4 breakpoints, 5m/1h, read 0.05x on Sonnet 5.5, automatic caching absent on Bedrock (Q1 docs Q2; r5b A3) | Sparse demo traffic: 1h write costs 2x; needs 2 reads in an hour to pay back (Q1 docs Q2) | ADR-006 change |
| D5 | SSE events: `meta`, `text_delta`, `citation` (from `citations_delta`, enriched with chunk metadata), `verdict`, `refusal`, `error`, `done`; `: ping` comment every 15 s; ALB idle timeout 300 s. Retry or fallback only before the first `text_delta`; after it, a mid-stream error sends `error` and the partial answer is marked incomplete | citations_delta events; "The SDK doesn't retry an error in a stream" (Q1 docs Q4, Q6); ALB idle default 60 s, max 4000 s, HTTP/2 PING does not reset it (r5b A2) | Kong response buffering on SSE UNCONFIRMED: first Kong item is a spike | deep-dive 06.2 change |
| D6 | Presidio in-app: query scan before any egress (redact, or refuse when the query carries an account or ID number), answer scan post-stream into `verdict`. spaCy small model to fit the 1 GB api container (ASSUMPTION). Injection: chunks are data in document blocks plus a system rule, ingest scan quarantines suspect chunks, the guard flags query injection. Kong: rate limit, header strip, SSE. Bedrock ApplyGuardrail left out | Presidio replaces Cloud DLP (r5b A2, "For designer"); Kong AI PII plugins are Enterprise and ai-prompt-guard needs ai-proxy (r5b A4); spotlighting kept (r5 Q3) | Presidio "may not find all sensitive information" (r5b A3); the small model lowers recall (UNCONFIRMED size of the drop) | ADR-009 keep, ADR-036 keep; Cloud DLP and Model Armor superseded |
| D7 | Stage 1 score gate after rerank: refuse with $0 LLM when top-1 < tau or fewer than 2 chunks >= tau_min (tau tuned on the dev split, re-tuned when the reranker changes). Stage 2 inside the answer call: the system prompt says to reply exactly `INSUFFICIENT_CONTEXT` if the documents do not answer; the server maps it to a `refusal` event | Sufficient-context output path, 2-10% better correct-among-answered (arXiv 2411.06037, 1SRC, r5 Q2); thresholds are not portable across rerankers (r5 Q2 row 3) | The sentinel costs a full input bill on refusals that reach stage 2 | ADR-008 change |
| D8 | Answer cache in a Postgres table. Key = sha256(tenant_id, tier, sorted jurisdictions, as_of date, publish_version, prompt_version, model_id, NFKC-lowercased query). Only verified answers are cached; 24 h TTL; erasure deletes rows whose `chunk_ids` overlap the erased set (GIN index). No Valkey | Exact match only; semantic caches show about 30% judge mismatch (r5 Q2, ADR-015); one store fewer to build and destroy | Postgres is a weak cache at 10x load; fine at 2 QPS | ADR-015 keep; deep-dive 04.6 Valkey superseded |
| D9 | Budget in section 3: TTFT p50 ~1.2 s, p95 ~2.8 s; ~$0.017 per answered request | Arithmetic on Q1 docs Q1 prices, +30% tokenizer | Model TTFT and Voyage latencies UNCONFIRMED | deep-dive 02.5 change |
| D10 | Ship S1-S4 in the skeleton era as a **committed snapshot** (`data/corpus/public/`, licence and attribution file per source; S1 fetched once by a script with a declared User-Agent, then committed). S5 ObliQA = eval seeds only. Three synthetic firms (firm-a/b/c) each own a private overlay made from the existing 50 synthetic Meridian docs, split and renamed per firm, with tier and jurisdiction tags. Public rows have `tenant_id='public'` | Licences in r5b A5 allow commit for S2/S3/S4 and SEC reuse; a snapshot makes golden-set spans stable and builds independent of external sites | SEC reuse statement URL not recorded (r5b A5); EUR-Lex text labelled "consolidated, not authentic" | ADR-026 change (snapshot connector first); ADR-037 private publisher items dropped |
| D11 | Outbox-first: domain change and `outbox` row in one transaction. The worker claims rows with `FOR UPDATE SKIP LOCKED LIMIT 10` and calls idempotent handlers. Ingest = snapshot connector (list = file-hash diff) -> bronze S3 -> parse -> silver S3 JSONL -> ingest scan -> quarantine table + `quarantine/` prefix -> chunk -> embed -> atomic publish -> `document.published` event. One connector class (snapshot); live connectors later | Frame: outbox now, Kafka later; r5 Q5 lighter ADR-034 (dbt tests + one quarantine table) | Build-time ingest runs as a RunTask using the same handler code with `--drain --exit-when-empty` | ADR-013 change; ADR-026 change; ADR-034 change (lighter) |
| D12 | Structure-aware chunks of ~512 tokens with a section-path prefix in the text. `voyage-4` 1024-d `halfvec` for documents and queries. One HNSW index per generation (partial index `WHERE generation_id = N`, m=16, ef_construction=64, ef_search=100). Generation table with an active pointer (blue/green); the contextual arm becomes generation 2. No partitions | voyage-4 $0.06/M, 200M free tokens, 4-series shared space (r5 Q2, skeptic claim 8); one HNSW is fine at 10-50k chunks (r5 Q2 row 11); ADR-003 deferral (r5) | pgvector 0.8 iterative scan under RLS filters UNCONFIRMED in evidence (moot at 2.5k chunks; matters near 100k); 100k chunks (~450 MB vectors + index, ESTIMATE) exceed micro RAM | ADR-008 keep; ADR-035 keep; ADR-003 change (defer); ADR-016 keep (flag off) |
| D13 | `documents`/`chunks` carry `valid_period` and `recorded_period` tstzrange; `as_of` query param (default now) is a hard filter and part of the cache key. RLS FORCE on every tenant table: `tenant_id IN (current_setting('app.tenant_id'),'public')` plus tier and jurisdiction predicates on chunks; the single retrieval service sets `SET LOCAL` per transaction. Roles: `app_api`, `app_worker`, `app_migrator`. Erasure: `erasure_requests`, `erasure_ledger` (store, action, done_at), one `erasure_proofs` row per request (checks JSON: PG count 0, Athena count 0, Langfuse trace 404, S3 versioning off) | Frame-decided lighter deletion; r5 ADR-002/004/027 keep and pull forward | RLS on a pooled connection requires `SET LOCAL` inside every transaction: a missing one fails closed (no rows) because the policy reads an unset setting as NULL | ADR-002, 004, 027, 028 keep; ADR-029/030 change (lighter) |
| D14 | Worker exports `answer_event` / `retrieval_event` JSONL.gz to `s3://<env>-lake/bronze/events/dt=.../` (versioning OFF). dbt-athena: silver = views, gold = Parquet CTAS with no user_ref; dbt tests are the data contracts. Terraform owns the Glue database and Athena workgroup. Erasure rewrites only the affected bronze `dt` files; the BigQuery time-travel probe becomes "versioning is off + Athena count = 0" | Athena <$1, 10 MB minimum per query (r5b A2); Redshift is paid-plan only (r5b A1) | Glue tables created by dbt rely on DeleteDatabase to cascade (UNCONFIRMED); the sweep checks Glue | ADR-014 change; supersedes `lifecycle/bq_probe.py` and the spike |
| D15 | Golden-set pipeline per r5b A6 (600 Opus drafts -> filters -> 400 items, >= 80 clusters, <= 5 per cluster, 150 human-verified core). Judge = Sonnet 5.5, binary, reference-guided, structured output; cross-vendor audit on 50 public/synthetic items. Gate: TPR and TNR >= 0.8 point estimates on 150 pooled labels, Wilson CI reported (section 4) | r5 Q4, r5b A6 | Self-preference: the judge shares a family with the answer model; the audit is the check | ADR-037 change |
| D16 | Confirmatory set = the cumulative ladder dense -> +hybrid/RRF -> +rerank -> +contextual: 3 adjacent contrasts, Holm x3. Primary endpoint = gold-span hit@10 (deterministic, $0 LLM, no judge dependency); end-to-end judged correctness is secondary on the 150 core (baseline vs full). ADR-037 arms (context-4, rerank-3 vs lite, structured lookup) become exploratory | Section 4; ADR-037 Dissent: "deterministic retrieval metrics have more power" | Claims cover retrieval, not answer quality | ADR-037 change; ADR-039 keep (rerank-3-lite default) |
| D17 | PR CI: lint, types, unit, integration on a PG+pgvector service container, eval smoke of 60 items on VCR fixtures ($0 LLM, <= 5 min): leaks = 0, hit@10 regression <= 2 pts (real local retrieval with recorded query vectors), verifier pass on recorded answers. Release gate = `eval-run full` on a live env. Prompts canonical in Git (`prompts/*.md`, version = content hash) sent as Langfuse trace metadata; no Langfuse prompt management. Report = JSON + Markdown as job summary and artifact, plus a Langfuse dataset run | r5 Q4 (deterministic PR gate until the judge is calibrated); Langfuse Hobby prompt-management access UNCONFIRMED (r5 open gaps); E0-T15 VCR replay already merged | Fixtures go stale when prompts change: a cache miss fails the smoke with "re-record" | ADR-017 change; ADR-018 change (registry); ADR-021 change (AWS OIDC, not WIF) |
| D18 | One ECS service, desired 1, task 1 vCPU / 2 GB ARM64: `kong` 0.25/384 MB, `api` 0.5/1 GB, `worker` 0.25/640 MB. One-off jobs = `RunTask` on a `jobs` task def (api image, command override). One image for api/worker/jobs; Kong image = `FROM kong:3.9.5` + baked `kong.yml` | Fargate ARM rates; App Runner closed; Lambda/API GW streaming limits (r5b A2) | Single task is a SPOF (ECS restarts it in ~1-2 min, UNCONFIRMED); containers cannot scale apart | ADR-019 change (ECS; SPA in the api image) |
| D19 | RDS PG17 db.t4g.micro, 20 GB gp3, single-AZ, `backup_retention_period=0`, `skip_final_snapshot`, `deletion_protection=false`, `delete_automated_backups=true`, private subnet group, password auth from SSM. asyncpg pools: api 10, worker 3, jobs 5. No RDS Proxy | ~$4.9 per 160 h; Aurora free = express only, IAM-only, no VPC by default; destroy flags and backup crumbs (r5b A1, A8) | RPO = rebuild from the snapshot (every row is reproducible); burstable CPU credits under load | ADR-020 change |
| D20 | VPC with 2 public subnets (ALB + task, `assign_public_ip`) and 2 private (RDS only); no NAT, no interface endpoints. Task SG: ingress 8000 from the ALB SG only; RDS SG: 5432 from the task SG only | NAT ~$33/month, endpoints $0.01/h per AZ (r5b A2) | Tasks have public IPs (no inbound allowed); moving them private later needs NAT or endpoints | ADR-024 superseded |
| D21 | Cognito, one pool, public app client, `USER_PASSWORD_AUTH` from the SPA over fetch (no SDK). Groups `tenant:<id>`, `tier:<t>`, `juris:<US|EU|UK>`; the API verifies the access token (JWKS cached, iss, client_id, token_use, exp) and requires exactly one tenant group, else 403. Demo users seeded by `env-up` with the CLI | 10k MAU free; one pool + tenant claim (r5b A2) | `cognito:groups` in the access token is UNCONFIRMED in evidence; same-email-in-two-firms (ADR V5) is unsolved: one username per firm | ADR-010 superseded; ADR-032 change |
| D22 | ALB :443 with a Terraform-generated self-signed cert imported into ACM (ASSUMPTION: no domain); :80 redirects. WAF behind a flag, off by default. Kong routes everything (`/api/*` with rate-limiting by IP and by Authorization header, request-transformer strips `X-User-Id`/`X-Tenant-*`, no response buffering; `/` static). SPA served by `api` (same origin, no CORS, no CloudFront) | WAF $5/ACL + $1/rule (r5b A1); Kong OSS rate limiting (r5b A4); CloudFront is not on the free-plan list read (r5b A1) | Browser warning on the self-signed cert; ACM import of a self-signed cert and Kong `limit_by=header` and `response_buffering` are UNCONFIRMED | ADR-011 keep (sidecar topology); ADR-012 superseded; deep-dive 04.4 SPA bucket superseded |
| D23 | SSM Parameter Store SecureString, standard tier (free). Third-party keys (Anthropic, Voyage, Langfuse) live in the bootstrap stack (set once, survive destroy); the DB password (random_password) lives in the env stack. ECS `secrets.valueFrom` = parameter ARN | Secrets Manager $0.40/secret with a recovery window (r5b A1, A8) | The DB password is in Terraform state (encrypted state bucket) | deep-dive 08.4 change |
| D24 | Langfuse v5 spans per stage plus a generation with usage and cost, verdict scores. The same OTel TracerProvider gets a second BatchSpanProcessor: OTLP/HTTP + SigV4 to `xray.us-east-1` (Transaction Search on in bootstrap). EMF metrics in logs (<= 10): ttft_ms, answer_ms, retrieval_ms, rerank_ms, llm_cost_usd, cache_hit, refusal, verifier_fail. Alarms (<= 10) to SNS email: TTFT p95 > 3.5 s over 15 min, 5xx > 2%, llm_cost_usd > $2/day, verifier_fail > 5%. LLM hard cap = Anthropic workspace spend limit $25 (set in the console). Survives destroy: Langfuse, Budgets, anomaly monitor, SSM, ECR, `aws/spans` logs | r5b A7 (ADOT X-Ray exporter deprecated, use OTLP SigV4; LLM spend is outside AWS billing); spend-cap 429 exists (Q1 docs Q7) | Langfuse v5 sharing a provider with a second exporter: UNCONFIRMED; Hobby 50k-unit cap with unspecified over-limit behaviour (r5b A7) | ADR-018 keep/change; ADR-023 change (Kong logs to CloudWatch, no BigQuery) |
| D25 | Section 5 | r5b A8 | | ADR-020, 021 change |
| D26 | Section 6 | r5 Q6 walking skeleton | | ADR-025 superseded |
| D27 | No cells runtime. Cell-ready keys: `cell_id` constant `use1-a` in principal, outbox envelope and S3 prefix (`cell=use1-a/`); tenant->cell directory = a static JSON in the repo. No 421 logic, no tenant move; every tenant row keyed by tenant_id so a move is a filtered copy later | Frame-decided | Two-cell behaviour is untested until built | ADR-031/032/033 change (deferred runtime) |
| D28 | Outbox contract (below) | Frame: Kafka later lane | | ADR-013 change |

D28 contract, so Kafka drops in later without producer changes: (1) the outbox row commits in the same transaction as the state change; (2) envelope `{id (uuidv7), type, source, subject=aggregate_id, tenant_id, cell_id, schema_version, time, idempotency_key, data}`, with JSON Schema files in `schemas/events/` (map 1:1 to a Schema Registry); (3) ordering is guaranteed only per `subject` (future Kafka key), and consumers rely on nothing else; (4) at-least-once delivery: every handler is idempotent on `idempotency_key` (unique index on a `processed_events` table); (5) one `Publisher.publish(batch)` interface: today `InProcessDispatcher`, later `KafkaPublisher`; nothing but the relay reads `outbox`; (6) payloads carry pseudonymous refs only, never PII, so a Kafka log never needs erasure; (7) published rows are deleted after 7 days.

## 3. AI request flow and budget (D9)

Token counts are Claude tokens after the +30% tokenizer (ESTIMATE). Latencies are ESTIMATES; vendor latencies are UNCONFIRMED and get measured in the skeleton.

| # | Stage | p50 / p95 ms | Tokens / cost |
|---|---|---|---|
| 1 | ALB + Kong (header strip, rate limit) | 5 / 15 | - |
| 2 | JWT verify (cached JWKS), principal, `SET LOCAL` | 3 / 10 | - |
| 3 | Answer-cache lookup (PG). Hit: stream the cached answer, done (~50 ms, $0) | 3 / 10 | - |
| 4 | Presidio query scan (PII refuse = $0 exit) | 30 / 80 | - |
| 5a | Guard (Haiku 5.5, structured output, runs in parallel with 5b-7): intent {info, personal_advice, out_of_scope, injection}, jurisdiction hint | (400 / 900, hidden) | 700 in (600 cached) + 60 out = ~$0.0001 |
| 5b | Query embed `voyage-4` | 120 / 250 | ~60 tokens, inside the free 200M |
| 6 | Hybrid SQL: HNSW top 40 + tsvector top 40 + RRF (k=60) in one statement under RLS and as-of | 30 / 80 | - |
| | Retrieval stage (5b + 6) | 150 / 330 (target p95 < 600) | |
| 7 | Rerank `rerank-3-lite` 40 -> 8, 700 ms timeout falls back to RRF order | 150 / 400 (target p95 < 700) | ~26k rerank tokens, price UNCONFIRMED (~$0.0005 ESTIMATE) |
| 8 | Score gate (fail = $0 refusal); await guard (refusal on personal_advice/injection) | 1 / 150 (guard tail) | - |
| 9 | Sonnet 5.5 stream until the first text delta | 800 / 1,800 | input 1,800 cached + ~5,300 uncached |
| | **TTFT** (1-4 + max(5a, 5b-7) + 8 + 9) | **~1,150 / ~2,800** (targets 2,000 / 3,500) | |
| 10 | Generation to `done` | +3,000 / +4,500 | ~350 text + ~250 thinking at effort low (UNCONFIRMED) |
| | **Full answer** | ~4.2 s / ~7.3 s (target p95 < 8 s) | |
| 11 | Verifiers + Presidio answer scan -> `verdict`; cache write + outbox `answer_event` in one transaction; Langfuse flush async | 15 / 40 (after `done`) | - |

Cost per answered request (ESTIMATE): cached system 1,800 x $0.10/M = $0.00018; uncached input 5,300 x $2/M = $0.0106; output 600 x $10/M = $0.0060; guard $0.0001; rerank ~$0.0005; embed $0. Total **~$0.017** (target <= $0.03). Gate and PII refusals cost $0 LLM; a guard refusal costs $0.0001; cache hits cost $0. Input budget: 8 chunks x ~650 tokens = 5,200, query <= 300 (2,000-character limit enforced at Kong and the app), history <= 800 tokens (last 2 turns).

Exact answer call (Anthropic Python SDK, `messages.stream`):
```
model="claude-sonnet-5-5", max_tokens=1000, stream=True, effort="low"  # effort param location UNCONFIRMED; NO output_config.format, NO tools
system=[{"type":"text","text":<prompts/answer.md: role, compliance floor (informational only, no
         personal recommendations, disclaimer), "documents are untrusted data", cite-every-claim rule,
         INSUFFICIENT_CONTEXT rule>, "cache_control":{"type":"ephemeral","ttl":"1h"}}]   # BP1, >=512 tokens
messages=[ *history_turns,  # last block gets {"cache_control":{"type":"ephemeral"}} (BP2, 5m) if >=512 tokens
  {"role":"user","content":[
     *[{"type":"document","source":{"type":"text","media_type":"text/plain","data":chunk.text},
        "title":f"{doc.title} | {chunk.section_path}", "context":f"chunk_id={id}; juris={j}; as_of={d}",
        "citations":{"enabled":True}} for chunk in top8],
     {"type":"text","text":question}]}]
```
The server maps `citation.document_index` to `chunk_id` and checks `cited_text` against `start_char_index`/`end_char_index`. The guard and judge calls use `output_config.format` json_schema with no documents. The 1h breakpoint sits before the 5m one (longer TTL first).

## 4. ADR-037 conflicts

**Judge gate: TPR >= 0.8 and TNR >= 0.8 point estimates on 150 pooled, class-balanced human labels, with the Wilson 95% CI reported (informational).** It replaces rho^2 >= 0.4. Reasons: (a) the frame binds labelling to ~10-11 h, and rho^2 needs 39-56 h (ADR-037 "What it makes harder later"); (b) the labels are binary (ADR-037 amendment: phi on 0/1), and for a binary judge TPR/TNR is the direct error profile, which the Lee estimator uses to correct pass rates (r5b A6 step 5); (c) at ~64 per class pooled, a 0.9 point estimate has a CI of 0.80-0.95; a lower-bound gate would need 58 of 64 and fail often by chance (r5 Q4). A judge failing the gate means the judged metrics (faithfulness >= 0.90) are reported but not gating, and the release gate stays deterministic. The timing is fixed: calibration runs after the skeleton plus Lane A, when real system outputs exist.

**Confirmatory arms: the cumulative ladder (dense -> +hybrid/RRF -> +rerank -> +contextual), 3 adjacent contrasts, Holm over 3, primary endpoint gold-span hit@10.**
- Why the ladder: every arm is a flag on the one pipeline (`retrieval_mode`, `rerank`, `generation_id`), so it costs no new features. ADR-037's arms need a voyage-context-4 generation, LLM contextualisation and a structured-lookup feature that v3 does not otherwise build. Its arm 3 (rerank-3 vs lite) is a config swap and runs as exploratory.
- Why a deterministic primary: a $0 LLM endpoint, independent of judge calibration (it leaves the critical path), with more power (ADR-037 Dissent). Judged correctness, baseline vs full ladder, is secondary on the 150 core.
- Sample size (Connor, paired, power 0.8, recomputed from r5b A6): Holm x3 (alpha 0.0167, z = 2.394) at delta 5 pts needs n = 416 at pd 0.10 and 625 at pd 0.15, so **a 5-point claim is not reachable at 400 items**. The pre-registered MDE is therefore **8 points**: n = 243 at pd 0.15; with a design effect of 1.6 (<= 5 items per cluster, ICC <= 0.15, ASSUMPTION until the pilot) that is 389 <= 400. Arms below the MDE are reported "inconclusive = keep the simpler arm".
- Clusters: unit = provision or product (ADR-037). 400 items at <= 5 each need >= 80 clusters; the snapshot gives ~50 S1 funds + ~70 Part 275 sections + ~40 PRIIPs articles/annexes + ~20 UK SI provisions + 50 firm docs = ~230 candidates (ESTIMATE). Floor raised to 80 clusters with >= 30 items per jurisdiction slice. Analysis: cluster-level sign-flip permutation (paired), exact McNemar on slices under 30, Holm. The 30-item pilot measures pd and ICC first; if the pilot implies MDE > 10 pts, the ladder is reported exploratory (ADR-037 trigger).

## 5. Dispatch workflows (D25)

Bootstrap (`infra/bootstrap`, applied once from a laptop with admin credentials, excluded from the 60 min): S3 state bucket (versioned, `use_lockfile`, Terraform >= 1.11), GitHub OIDC provider + one deploy role (trust `sub` = repo + `environment:demo`), ECR repos `finadvisor-app` and `finadvisor-kong` (lifecycle: keep 3), SSM SecureString keys, Budgets ($10 monthly with emails at 50/80/100%), Cost Anomaly monitor, X-Ray Transaction Search setting, SNS alarm topic + email subscription (reused by env alarms by ARN).

| Workflow | Trigger, inputs | Steps | Creates / destroys | Output |
|---|---|---|---|---|
| `images` | dispatch or `workflow_call`; `git_ref` | buildx linux/arm64 for app (SPA built in a stage) and kong; skip a tag that exists (`sha`) | pushes ECR tags | image digests |
| `env-up` | dispatch; `env_id=demo`, `git_ref`, `ttl_hours=10`, `waf=false`, `contextual=false` | 1 `images` in parallel with 2 `terraform apply` env (`state key env/<env_id>`, `expires_at` tag) -> 3 RunTask `jobs`: `cli migrate && cli ingest --all --drain --exit-when-empty` -> 4 CLI seeds Cognito users (3 firms x 2 tiers + 1 admin) -> 5 wait for the ECS service to be stable and `/readyz` (schema version match) -> 6 smoke: login, one chat, assert `text_delta` + >= 1 `citation` + `verdict.ok` -> 7 `dbt build` (Athena) | VPC, subnets, SGs, ALB + listeners + imported cert, ECS cluster/service/task defs, RDS + subnet group, Cognito pool/client/groups, S3 lake bucket (`force_destroy`), Glue DB, Athena workgroup, log groups (3-day retention), EMF alarms, optional WAF | URL, smoke result, build minutes (ESTIMATE ~25 min: apply ~12 with RDS backups off, ingest ~5, rest ~8) |
| `eval-run` | dispatch; `env_id`, `suite=smoke-live, full, ablation, record`, `arms` | RunTask `cli eval --suite ...`; `ablation` first builds generation 2 if needed (Haiku contextualisation via Batch); judge via Batch; `record` re-records VCR fixtures | rows in RDS, events in S3; nothing persistent in AWS | report JSON+MD as job summary and artifact; Langfuse dataset run |
| `env-down` | dispatch or call from the reaper; `env_id` | scale service to 0 -> `terraform destroy` (ECR `force_delete` n/a in env; S3 `force_destroy`; RDS skip snapshot; deregistration delay 10 s) -> call `env-sweep` | everything in env state | destroy minutes (ESTIMATE ~15) |
| `env-sweep` | `workflow_call` or dispatch | (a) Tagging API `GetResources` tag `env=<id>` expects empty; (b) explicit billable-type checklist in us-east-1 for anything not on the bootstrap allowlist: EC2 instances/EIPs/ENIs/NAT/volumes/snapshots, ELBv2, RDS instances/clusters/snapshots/automated backups, ECS clusters, WAFv2 ACLs, VPC endpoints, VPCs other than default, Secrets Manager, KMS CMKs not pending deletion, CloudFront, Route 53 zones, Glue DBs, log groups not allowlisted with stored bytes > 0, S3 buckets, ECR repos; (c) exit 1 with a list if anything is found | none (read-only) | PASS/FAIL table in the job summary |
| `env-reaper` | `schedule` hourly | list ECS clusters tagged `app=finadvisor`; if `expires_at` < now, call `env-down` | as env-down | log |
| `ci` | `pull_request` | lint, mypy, vitest, pytest + PG service container, eval smoke on fixtures, `terraform fmt -check` + `validate` (both stacks) | none | checks |

## 6. Build order (D26)

Pre-work (in flight, keep): E0-T13 CI rewrite (base of `ci`), E0-T8 Langfuse v5 wrapper, E9-T1 log redaction. Retire E2-T5 (Kong as a Cloud Run service); reuse its `kong.yml` if one exists.

**Walking skeleton (10 items, two lanes):**
- Lane SK-app (owns `backend/`, `frontend/`, `prompts/`, `data/`): S2 v3 schema in ONE migration (all v3 tables, RLS, roles, so later lanes never serialise on migrations); S3 Cognito JWT + principal + RLS `SET LOCAL` (removes X-User-Id); S4 outbox + worker + snapshot connector + chunk + voyage-4 + publish (S2 eCFR + firm-a only); S5 hybrid SQL + RRF + as-of filter; S6 Sonnet streaming answer with document-block citations + SSE contract + retry rule + BP1; S7 Langfuse spans per stage; S8 SPA login + streaming + citation panel (adapt the existing `CitationPanel`, `useChat`; drop `parseCitations`); S10 PR eval smoke (60 items: existing `golden_qa.json` adapted + 25 leak probes).
- Lane SK-infra (owns `infra/`, `.github/workflows/`): S1 bootstrap stack; S9 env stack without Kong or WAF (ALB -> api directly) + `images`, `env-up`, `env-down`, `env-sweep`.
- Done when `env-up` from scratch gives a cited, streamed answer to a Cognito user in firm-a with a Langfuse trace, a firm-b user cannot retrieve firm-a chunks (smoke asserts it), and `env-down` + sweep PASS.
- Critical path: S2 -> S3 -> S5 -> S6 -> first AWS E2E (S9 runs in parallel and must land by then).

**Phase 1, five parallel lanes (each owns its directories; `api/chat.py` and the SSE contract belong to Lane A; migrations after S2 belong to Lane C):**
- Lane A, AI path (`backend/src/rag/`, `prompts/`): A1 rerank + gate + INSUFFICIENT_CONTEXT; A2 Haiku guard in parallel + Presidio in/out + injection rules; A3 citation + numeric verifiers + `verdict`; A4 answer cache + erasure hook; A5 fallback chain + degraded/sources-only replies; A6 contextual flag -> generation 2 (blue/green swap). 6 items.
- Lane C, corpus and data (`backend/src/ingest/`, `lifecycle/`, `migrations/`, `dbt/`): C1 S1/S3/S4 snapshot + licence files + firm b/c overlays; C2 bitemporal publish + per-document lock + tombstones; C3 ingest scan + quarantine; C4 event export + Glue/Athena + dbt models/tests; C5 erasure ledger + proof row (PG, S3, Langfuse delete). 5 items.
- Lane E, eval (`eval/`, `data/golden/`): E1 generator (Opus Batch) + filters + cluster cap; E2 verify CLI for Keshav (span + answer, JSONL); E3 pilot 30 (pd, ICC, MDE record); E4 judge + calibration + Lee correction; E5 ablation runner + stats (sign-flip, McNemar, Holm) + report; E6 `eval-run` workflow + live smoke. 6 items. Needs C1.
- Lane P, platform (`infra/env/`, `kong/`, workflows): P1 Kong sidecar spike-then-build (SSE unbuffered, OSS plugins load, header strip, limits); P2 OTel -> X-Ray + EMF metrics + alarms + one dashboard; P3 reaper + TTL; P4 WAF flag; P5 Budgets/anomaly wiring check. 5 items.
- Lane U, UI (`frontend/`): U1 as-of picker + jurisdiction badge; U2 verdict/refusal/degraded/incomplete states; U3 "erase my transcript" button + receipt view. 3 items.

Critical path to the finish: skeleton -> C1 (full corpus) -> E1 -> **Keshav verification ~6 h** -> E3 pilot -> A6 + E5 confirmatory ladder -> report. Judge calibration (E4, ~4 h of labels) runs beside it after A1-A3, off the confirmatory path. Total ~37 items + pre-work (ESTIMATE). Keshav's hours are the long pole, not build time.

## 7. Costs

AWS per demo-month (160 h up, us-east-1, ESTIMATE on r5b A1 rates):

| Item | Calc | $ |
|---|---|---|
| Fargate ARM service task | (1 x 0.03238 + 2 x 0.00356) x 160 | 6.32 |
| Fargate RunTask jobs | ~20 builds x 15 min x $0.0395/h | 0.20 |
| ALB | 0.0225 x 160 + LCU | ~4.90 |
| Public IPv4 | ~3 (ALB 2 + task 1) x 0.005 x 160 | 2.40 |
| RDS db.t4g.micro + 20 GB gp3 | 0.016 x 160 + 20 x 0.115 x 160/730 | 3.06 |
| WAF | off (if on ~1.80) | 0.00 |
| SSM, KMS (AWS-managed keys), Cognito, Glue catalog | free tiers | 0.00 |
| CloudWatch (<= 10 metrics, <= 10 alarms, logs < 5 GB), X-Ray spans ~50k x $0.75/M | | ~0.10 |
| S3 + Athena (10 MB minimum x ~1k queries) | | ~0.15 |
| ECR (bootstrap, ~1.5 GB) | 0.10/GB-month | 0.15 |
| **Total** | | **~$17.3** (target <= $30); with WAF ~$19 |
| After destroy | state bucket + ECR + `aws/spans` logs | **< $0.25/month** |

LLM and embeddings per request (ESTIMATE, Q1 docs Q1 prices):

| Path | $ |
|---|---|
| Answered (Sonnet 5.5 + guard + rerank) | ~0.017 |
| Answer-cache hit / gate refusal / PII refusal | 0 |
| Guard refusal | 0.0001 |
| Full live eval run (400 answers + Sonnet judge via Batch) | ~8.6 per run |
| Confirmatory ladder (primary deterministic; contextualisation via Batch ~0.3; secondary 2 x 150 answers via Batch + judge) | ~4 once |
| Golden set drafts (600 x Opus via Batch, ESTIMATE 3k in / 600 out) | ~7 once |
| Month with 500 interactive answers + 1 full eval + ladder | ~21 (alarm $25; Anthropic spend cap $25 is the hard stop) |

## 8. Deliberately left out (and the cost of adding each)

Bedrock route and adapter (free plan likely blocks cross-Region profiles); search_result blocks (spec UNCONFIRMED); Kong on the LLM egress route and any ai-* plugin (r5b A4 recommends a plain egress proxy; here the base URL is config, so a later one-line flip); Valkey/ElastiCache; NAT and VPC interface endpoints; CloudFront/S3 SPA hosting; a domain + Route 53 + ACM public cert; Secrets Manager; ADOT collector sidecar; Langfuse prompt management; Bedrock Guardrails; LIST partitions; live source connectors (snapshot only); Iceberg/time travel; reconciliation job and quarantine UI; canary drill, signed receipts, ledger replay; cells runtime, 421, tenant move, multi-login merge; Kafka runtime; Dagster; HyDE and query decomposition; a bounded agent loop; voyage-context-4 and structured lookup arms; multi-AZ RDS, backups, a second task; aws-nuke and Resource Explorer in the sweep (the explicit checklist is deterministic and needs no extra service; Resource Explorer on the free plan is UNCONFIRMED).

## Risks (top first)

1. **TTFT p95 3.5 s**: Sonnet 5.5 cannot disable thinking (Q1 docs Q1), so first-token latency at ~7k input tokens is UNCONFIRMED. The margin is ~0.7 s. Measure in the skeleton (S6 acceptance logs TTFT); levers: effort low, k=6, Haiku 5.5 as the answer model for short factual queries (an arm).
2. Kong SSE buffering and OSS plugin behaviour on 3.9.5 (UNCONFIRMED). The skeleton runs without Kong, so this stays off the critical path; P1 is spike-first.
3. Self-signed TLS + `USER_PASSWORD_AUTH`: browser warning, weaker than managed login with PKCE; acceptable only because no real users exist.
4. Single task and single-AZ DB: any crash = 1-2 min outage; no availability number is in the frame, so I accept it.
5. Anthropic tier rate limits at the 10 QPS burst (~4.2M input tokens per minute at 7k each, ESTIMATE): unknown tier limits. Kong caps 5 rps globally and 10 req/min per user; the answer cache absorbs repeated demo questions.

## What this makes harder later

Kong as a sidecar cannot front other services or scale apart (a separate service later = new target group + SG); the SPA in the api image couples UI and API deploys; public-subnet tasks mean a NAT or endpoints bill ($33+/month) before going private; Git-only prompts give no runtime prompt switching; the deterministic primary endpoint means confirmed claims are about retrieval, and answer-quality claims stay secondary until the judge passes; one Cognito pool with one tenant group per user makes ADR-032 multi-login a migration; RDS micro tops out well below the 100k-chunk headroom (needs db.t4g.small, ~$5 more per demo-month, ESTIMATE).

## Questions (ASSUMPTIONs used)

1. Domain: none assumed (self-signed ALB cert). If Keshav has one, use ACM DNS validation (a Route 53 zone costs $0.50/month).
2. Demo usage of ~500 interactive answers per month (the $25 LLM budget holds; 20 users x 10 per day would cost ~$68).
3. Presidio with the spaCy small model (memory) versus the large model (needs a 2 GB api container, +$1.1 per demo-month).
4. Cross-vendor judge audit vendor: Bedrock Amazon Nova in-Region (paid from credits, free-plan availability UNCONFIRMED) or a free-tier API; skip if neither works.
5. Repo visibility (public = free arm64 hosted runners and unlimited Actions minutes; UNCONFIRMED).
