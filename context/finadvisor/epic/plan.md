# finadvisor: implementation plan (v3, AWS)

Binding plan for the v3 architecture. It replaces the v2 / round-4 plan (14 epics E0-E13, 315 tickets); ADR-053 retires that plan (supersedes ADR-025). The build stays paused until Keshav releases it.

Sources: [decision-v3](../library/research/r5/decision-v3.md) (D1-D28, ADR-040..053), [architecture.md](../arch/architecture.md), the v3 deep-dives `arch/deep-dive/05`, `05-1`, `08`, `09`, `11`, `12`, `13`, `14`, and the review of the old plan [r5 synthesis](../library/research/r5/synthesis.md). Draft: `memory/workflows/wf-20261213-1421-3a8e/plan-v3-draft.md`.

Rules: free option wins every tie (R5); nothing paid beyond the AWS free plan (us-east-1) and Langfuse Hobby; no GCP. Out of scope: Kafka runtime, cells runtime, tenant move, multi-login, Bedrock live route, Kong ai-* and Enterprise plugins (section 8).

## 1. Epics are lanes

Nine epics. `E0` is the carried foundation; `E14`-`E21` are the eight parallel lanes of D26. New keys start at E14 so no v2 key is reused (keys never change). The lane of a ticket is its `epic`.

| Epic | Lane | Folder | Owns | Arch |
|---|---|---|---|---|
| E0 | L-FOUND | `E0-foundation` | carried v2 foundation: 12 done, CI rewrite, scanners, Langfuse wrapper | 14.3, 09.1, ADR-051, ADR-052 |
| E14 | L-INFRA | `E14-infra-and-delivery` | Terraform bootstrap/core/app/edge, all workflows, Kong image + config, ALB/CloudFront/WAF, sweep, TTL | 14, 08.3, ADR-040, 041, 052 |
| E15 | L-GATEWAY | `E15-llm-gateway` | `llm_gateway`, answer workflow, cache layout, retry/breaker/degrade, budget guard, cassettes, SSE mapper | 12.2-12.4, 12.6, 12.8-12.10, ADR-043, 044 |
| E16 | L-RAG | `E16-rag-core` | schema + RLS + bitemporal, roles, JWT + principal, embeddings, hybrid SQL, rerank, gate, answer cache, cell-ready keys | 05, 05-1, 12.11, 08.2, ADR-042, 048, 049 |
| E17 | L-DATA | `E17-data-platform` | connectors S1-S4, ingest run-task, outbox relay, bronze/silver/quarantine, dbt-athena, erasure | 05.5-05.7, 05-1 5.15, ADR-046, 047 |
| E18 | L-EVAL | `E18-evaluation-llmops` | replay harness, golden-gen, labelling, judge, stats, ladder, release gate, online eval, prompt mirror | 13, ADR-050 |
| E19 | L-SAFE | `E19-safety` | citation + numeric verifiers, input/output guards, injection and PII sets, refusal, OWASP map | 08, 12.5, 12.7, ADR-045 |
| E20 | L-OBS | `E20-observability` | JSON logs, OTel/X-Ray, EMF metrics, alarms, Langfuse unit budget, spend export, readiness | 09, ADR-051 |
| E21 | L-UI | `E21-spa` | Cognito PKCE login, SSE client, cited answer, degraded/refusal UI, Playwright | 12.8, 08.2, 08.8 |

Every lane depends on `E0` (CI green). Lanes start once the interfaces are frozen: `GatewayRequest/GatewayEvent` (E15-T2), `Retriever` result schema (E16-T6), SSE contract (E15-T4), eval report schema (E18-T2).

## 2. Phases (D26)

| Phase | Outcome | Gate | Tickets |
|---|---|---|---|
| 0 Spikes (days 1-2, parallel, each <= half a day) | S-A1, S-K1, S-C1, S-V1, S-O1, S-D1, S-C2, Lambda free-plan check | each result is an ADR addendum; a failed spike selects its recorded fallback | E14-T1, E14-T2, E14-T3, E15-T1, E16-T1, E16-T12, E17-T1, E20-T1 |
| 1 Walking skeleton (first slice) | env-up, env-down + sweep, JWT, RLS on all tables, S2 ingested, hybrid retrieval, `llm_gateway` v0, cited answer + citation verifier, SSE, Langfuse trace, Kong 3.9.5 plain proxy, CloudFront + ALB, SPA login, 10-item eval smoke | E14-T11 smoke green on a built env, then destroyed with sweep = 0 | section 3, "Slice 1" column |
| 2 Quality core | S3/S4/S1 ingest, rerank, gate, numeric gate, guards, injection/PII sets, golden-gen, span-verify batch, stats | >= 80 clusters; golden validator green | E16-T7, T8; E17-T3..T6, T8, T11; E18-T3..T5, T8; E19-T3..T6 |
| 3 LLMOps loop | judge labels + calibration, ladder A0-A3, prompt mirror, online judge, alarms, budget guard, `eval-run`, release gate | release gate (13.6) passes on a built env | E18-T6, T7, T9..T13; E15-T5, T6, T7; E19-T7; E20-T2..T7; E21-T4, T5; E14-T12, T14 |
| 4 Data platform | outbox relay, dbt/Athena gold, erasure ledger + proof + drill, `reindex-drill`, cell-ready keys + 421 | erasure probe: 0 rows, no S3 key holds the id | E17-T7, T9, T10; E14-T13; E16-T9, T10, T11 |
| 5 Later lanes | Kafka relay (D28), Bedrock live route, agentic arm, WAF tuning, ADR-037 exploratory arms | optional; no tickets in v3 | none |

## 3. Tickets by lane

Size: S = half a day, M = one day (used for the critical path; no L). Status `todo` unless noted. Kept tickets keep their key and history.

### E0 L-FOUND (carried)
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E0-T1..T7, T9..T12, T15 | v2 foundation (12 tickets) | as in files | as in files (all done) | done |
| E0-T13 | Finish CI rewrite: lockfile installs, service containers, all checks (in_progress, scope unchanged) | M | E0-T2, E0-T4, E0-T6, E0-T9, E0-T10, E0-T12 (all done) | yes |
| E0-T14 | trivy, gitleaks, pip-audit jobs that fail the PR | M | E0-T2, E0-T10, E0-T13 | yes |
| E0-T8 | Langfuse SDK 5.x wrapper; capture off on sensitive spans, `mask_otel_spans` (in_progress) | M | E0-T1, E0-T3, E0-T6 (done) | yes |

### E14 L-INFRA
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E14-T1 | Spike S-A1: CloudFront on the free plan, SSE through it, 30 s read timeout with 15 s pings | S | - | yes |
| E14-T2 | Spike S-K1: Kong 3.9.5 SSE no-buffer; which OSS plugins load unlicensed | S | - | yes |
| E14-T3 | Spike: Lambda + EventBridge inside the free plan (dev 5) | S | - | |
| E2-T5 | Kong 3.9.5 image + DB-less `kong.yml` (strip identity headers, rate limit, size limit, correlation id, no-buffer SSE); retargeted, in_progress, branch kept | M | E14-T2 | yes |
| E14-T4 | Terraform bootstrap stack: state bucket with `use_lockfile`, ECR, GitHub OIDC roles, SNS topic, 2 Budgets, persist bucket | M | E0-T13 | yes |
| E14-T5 | Terraform `core`: VPC (2 public, 2 private, no NAT, S3 gateway endpoint), SGs, RDS PG17 micro, ECS cluster, Cognito pool, SSM params | M | E14-T4 | yes |
| E14-T6 | Terraform `app`: one ECS service, 3-container ARM task (kong, api, worker), ALB idle 300 s, prefix list + secret header | M | E14-T5, E2-T5 | yes |
| E14-T7 | Terraform `edge`: CloudFront (OAC SPA bucket + ALB origin), WAF flag `waf_enabled`; ALB-HTTPS fallback if S-A1 fails | M | E14-T6, E14-T1 | yes |
| E14-T8 | `env-up` workflow 1a-1g: bootstrap -> infra -> migrate + ingest -> backend -> frontend -> evals -> report | M | E14-T7 | yes |
| E14-T9 | `env-down` + `sweep`: tagging API, Resource Explorer, direct checks, aws-nuke dry-run, next-day Cost Explorer | M | E14-T8 | yes |
| E14-T10 | PR CI v3 deltas: PG17 + pgvector service container, no Kafka container, terraform fmt/validate, tflint, checkov | S | E0-T13 | yes |
| E14-T11 | Skeleton smoke `80-smoke` on a built env (login -> streamed cited answer -> Langfuse trace), then destroy with sweep = 0 (phase 1 gate) | M | E14-T8, E14-T9, E15-T4, E16-T4, E17-T2, E18-T2, E19-T1, E19-T2, E21-T1, E21-T3, E0-T8, E9-T1 | yes |
| E14-T12 | TTL reaper: layer 1 GitHub cron; layer 2 Lambda at TTL+2h only if E14-T3 passed | S | E14-T9, E14-T3 | |
| E14-T13 | `reindex-drill` and `erasure-drill` workflows | S | E14-T8, E16-T10, E17-T10 | |
| E14-T14 | Release and rollback (14.8): tagged release, task-definition rollback | S | E14-T8 | |

### E15 L-GATEWAY
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E15-T1 | Spike S-C1: `search_result` spec, Haiku/Sonnet 5.5 citations, TTFT, rate tier, cache write cost | S | - | yes |
| E15-T2 | `llm_gateway` v0: `GatewayRequest/GatewayEvent`, Anthropic streaming adapter, two `cache_control` breakpoints, max_tokens 600, one retry (interface freeze) | M | E0-T13, E15-T1 | yes |
| E15-T3 | Cost meter, spend ledger writes, record/replay cassettes | S | E15-T2, E16-T2 | yes |
| E15-T4 | Fixed answer workflow (retrieve -> answer -> verify) and SSE mapper: 8 event types, 15 s ping (SSE contract freeze) | M | E15-T2, E16-T6 | yes |
| E15-T5 | Breaker and tier degrade Sonnet 5.5 -> Haiku 5.5 -> retrieval-only; concurrency slot and rate limits | M | E15-T2 | |
| E15-T6 | Budget guard: $25/month hard stop on live calls, ledger export to the persist bucket | S | E15-T3 | |
| E15-T7 | Bedrock adapter stub behind a flag, default off | S | E15-T2 | |
| E15-T8 | Langfuse generation spans from the gateway, capture off on sensitive spans | S | E15-T2, E0-T8 | yes |

### E16 L-RAG
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E16-T1 | Spike S-V1: Voyage latency, dim, free tier | S | - | yes |
| E16-T12 | Spike S-C2: Cognito same email in two tenants, custom claim in the token | S | - | yes |
| E16-T2 | v3 migrations: tenants (`kind` firm/public/eval, `llm_egress_ack`), bitemporal documents/chunks, halfvec 1024 + HNSW + FTS, ingest_jobs, outbox, messages, answer cache, spend ledger, embedding_generations | M | E0-T13 | yes |
| E16-T3 | Four roles, RLS ENABLE + FORCE on every table, leak matrix test | M | E16-T2 | yes |
| E16-T4 | Cognito JWT verify (PyJWT, cached JWKS; iss, client_id/aud, token_use, exp) and principal -> tenant session | M | E16-T3, E16-T12 | yes |
| E16-T5 | Voyage `voyage-4` embed client (query/document) with sha256 embedding cache | S | E16-T1, E16-T2 | yes |
| E16-T6 | Hybrid retrieval SQL: dense + FTS + RRF k=60, `as_of` hard filter, `Retriever` result schema (freeze) | M | E16-T3, E16-T5 | yes |
| E16-T7 | `rerank-3-lite` top 6 with timeout and RRF fallback | M | E16-T6 | |
| E16-T8 | Confidence gate (D7) fitted on the golden set | M | E16-T7, E18-T3 | |
| E16-T9 | Postgres answer cache: exact sha256 key, TTL 24 h, miss after a new version | S | E16-T6 | |
| E16-T10 | Embedding generations with active pointer switch | S | E16-T5 | |
| E16-T11 | Cell-ready keys and 421 on wrong cell | S | E16-T4 | |

### E17 L-DATA
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E17-T1 | Spike S-D1: Athena + dbt-athena behaviour, plain-Parquet erasure probe | S | - | yes |
| E17-T2 | S2 eCFR Part 275 committed-file connector, chunking, `ingest_jobs` run-task (chunks + job + outbox in one transaction) | M | E16-T2, E16-T5 | yes |
| E17-T3 | Connector protocol + HTTP fetch base (declared User-Agent, <= 10 req/s), bronze sha256 and silver layers | M | E17-T2 | |
| E17-T4 | S3 EUR-Lex connector | M | E17-T3 | |
| E17-T5 | S4 connector (per D10) | M | E17-T3 | |
| E17-T6 | S1 connector (per D10) | M | E17-T3 | |
| E17-T7 | Worker outbox relay (`SKIP LOCKED`) and the D28 contract | M | E17-T3 | |
| E17-T8 | Quarantine and Pandera silver validation | S | E17-T3 | |
| E17-T9 | Athena/Glue + dbt-athena gold: `corpus_stats`, `eval_results`, `llm_usage` | M | E17-T1, E17-T3 | |
| E17-T10 | Erasure ledger, proof and drill (0 rows, no S3 key holds the id) | M | E17-T9, E16-T3, E14-T5 | |
| E17-T11 | Three synthetic firms overlay (tier, jurisdiction, honeytokens) on public docs | S | E16-T3 | |

### E18 L-EVAL
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E18-T1 | Replay smoke harness, `local` target, 10 items, 0 live calls in PR CI | M | E15-T3, E16-T6 | yes |
| E18-T2 | `env` target and the eval report schema (freeze) | S | E18-T1 | yes |
| E18-T3 | Golden schema, validator and golden-gen (Opus batch): 400 items, >= 80 clusters, S5 seed | M | E17-T4, E17-T5, E17-T6, E18-T2 | |
| E18-T4 | Labelling CLI: span-verify and judge-label modes | M | E18-T2 | |
| E18-T5 | HUMAN: span-verify 150 core items (~6 h) | M | E18-T3, E18-T4 | |
| E18-T6 | Judge run: ~150 judge outputs (Opus batch) | S | E18-T5 | |
| E18-T7 | HUMAN: judge labels on 150 outputs (~3-4 h) | M | E18-T6 | |
| E18-T8 | Stats module: paired, cluster-aware, Holm m=3 (13.10 bullets) | M | E18-T2 | |
| E18-T9 | Judge calibration: TPR and TNR >= 0.8 on 150 labels | M | E18-T7, E18-T8 | |
| E18-T10 | Ladder run A0-A3 | M | E18-T9, E16-T7, E16-T8 | |
| E18-T11 | Release gate (13.6), `eval-run` workflow, deterministic CI gate | M | E18-T10, E14-T8 | |
| E18-T12 | Online sampling + judge on `messages` | S | E18-T9, E17-T7 | |
| E18-T13 | Prompts Git-canonical, mirrored best-effort to Langfuse | S | E15-T8 | |

### E19 L-SAFE
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E19-T1 | Citation verifier bound to citation ranges | M | E15-T2 | yes |
| E19-T2 | Input guard: Presidio (en_core_web_sm), injection heuristics, spotlighting, disclaimer | M | E0-T13 | yes |
| E19-T3 | Numeric gate | M | E19-T1, E15-T4 | |
| E19-T4 | Sentence-buffered PII-out scan | S | E15-T4 | |
| E19-T5 | Ingest scan into quarantine | S | E17-T8 | |
| E19-T6 | Injection ASR and PII eval sets | M | E18-T2 | |
| E19-T7 | Refusal policy, role policy + licence footers, OWASP LLM map test | S | E19-T1 | |

### E20 L-OBS
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E9-T1 | Structured JSON logging with redaction (blocked, kept; knob row now in 09 9.2.1) | M | - | yes |
| E20-T1 | Spike S-O1: OTLP with SigV4 to X-Ray from Python | S | - | yes |
| E20-T2 | OTel tracing to X-Ray (fallback ADOT, then logs-only) | M | E20-T1, E14-T6 | |
| E20-T3 | EMF metrics (<= 10) and one dashboard | M | E9-T1, E14-T6 | |
| E20-T4 | 4 alarms and SLOs to the SNS topic | M | E20-T3 | |
| E20-T5 | Langfuse unit counter and sampler (Hobby budget) | S | E0-T8 | |
| E20-T6 | Spend ledger export at env-down | S | E15-T6, E14-T9 | |
| E20-T7 | `/readyz` v3 checks (9.6) | S | E16-T3 | |

### E21 L-UI
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E8-T1 | Vite + React 19 + TS scaffold | - | - | done |
| E21-T1 | Cognito managed login with PKCE, tokens in memory | M | E8-T1, E16-T12 | yes |
| E21-T2 | fetch-based SSE client with sentence-gated rendering | M | E15-T4 | yes |
| E21-T3 | Cited answer UI: sanitized markdown, citation panels | M | E21-T2 | yes |
| E21-T4 | `degraded` / `refusal` UI, disclaimer and licence footers | S | E21-T3, E15-T5 | |
| E21-T5 | Playwright specs: login, streamed cited answer, refusal, 401 | M | E21-T4, E21-T1 | |

**First slice** (smallest running, testable product = phase 0 + 1): E0-T13, E0-T14, E0-T8, E9-T1, E2-T5, E14-T1, T2, T4..T11, E15-T1..T4, T8, E16-T1..T6, T12, E17-T1, T2, E18-T1, T2, E19-T1, T2, E20-T1, E21-T1..T3.

## 4. Dependencies

```mermaid
flowchart LR
  CI["E0-T13 CI"] --> MIG["E16-T2 migrations"] --> RLS["E16-T3 RLS"] --> RET["E16-T6 hybrid retrieval"]
  CI --> GW["E15-T2 gateway v0"] --> SSE["E15-T4 answer + SSE"]
  RET --> SSE
  MIG --> S2["E17-T2 S2 ingest"] --> CP["E17-T3 connector base"] --> CON["E17-T4/5/6 S3, S4, S1"]
  RET --> HAR["E18-T1/2 replay + env target"]
  CON --> GG["E18-T3 golden-gen"]
  HAR --> GG --> SV["E18-T5 human span-verify"] --> JO["E18-T6 judge run"] --> JL["E18-T7 human labels"] --> CAL["E18-T9 calibration"] --> LAD["E18-T10 ladder"] --> REL["E18-T11 release gate"]
  CI --> INF["E14-T4..T9 stacks + env-up/down"] --> SK["E14-T11 skeleton smoke"]
  SSE --> SK
  INF --> REL
```

Lanes run beside the critical path: L-SAFE, L-OBS, L-UI, L-DATA phase 4 and L-INFRA extras never sit on it.

## 5. Critical path (computed from `depends_on`, S = 0.5 d, M = 1 d)

| Plan | Total | Remaining (done = 0) | Chain |
|---|---|---|---|
| v2 (315 tickets) | 27.0 days, 31 tickets | 23.0 days | E0-T3 .. E0-T14 -> E1 -> E3 -> E4 -> E13-T7 -> E8-T4 .. E8-T16 (`plan-git-check.md` Part C) |
| v3 | 16.0 days, 17 tickets on the chain | 12.0 days (13 open tickets) | E0-T13 -> E16-T2 -> E16-T5 -> E17-T2 -> E17-T3 -> E17-T6 -> E18-T3 -> E18-T5 -> E18-T6 -> E18-T7 -> E18-T9 -> E18-T10 -> E18-T11 (full total chain starts E0-T3 -> E0-T9 -> E0-T11 -> E0-T12 -> E0-T13) |

Computed by the plan checker with the same script and weights as v2 (`memory/workflows/wf-20261213-1421-3a8e/plan-check.md`). The human labelling chain (E18-T5..T7, ~10-11 h) is the longest serial item; if labelling is late, the ladder's retrieval metrics (no judge) still run (13.9). The skeleton gate (E14-T11) runs beside it; lanes do not wait for the smoke, only for the frozen interfaces.

## 6. Decisions taken by the planner (2026-12-14, no asks)

| # | Item | Decision | Evidence |
|---|---|---|---|
| P1 | JWT library | PyJWT >= 2.15.1 with `PyJWKClient` (JWKS cache 300 s), `algorithms=["RS256"]`, check iss, token_use and client_id/aud in code; stay on the latest release (2026 CVEs were in PyJWKClient). joserfc and python-jose rejected (CVEs; python-jose unmaintained since 2025-05). `aws-jwt-verify` is JS only | `memory/workflows/wf-20261213-1421-3a8e/plan-pins.md` |
| P2 | Kong | `kong:3.9.5` exists (2026-12-02, amd64 + arm64), latest 3.9.x; E2-T5 retargets to it, keeps its branch `feat/E2-T5-fa-gateway-cloud-run-service-with-kong` (no own commits yet) and drops the Cloud Run part (ECS wiring is E14-T6) | plan-pins.md, plan-git-check.md Part B |
| P3 | RDS PG / pgvector | Pin RDS PostgreSQL 17.12 (pgvector 0.8.6); the design floor stays pgvector >= 0.8.1 (exact 0.8.1 only on 17.8/17.9). us-east-1 availability confirmed by E14-T5 at apply | plan-pins.md |
| P4 | Library pins | langfuse 5.3.0, anthropic 2.21.0, FastAPI 0.168.1 (0.162 is not current; E15-T4 confirms `fastapi.sse` in the pinned release, else sse-starlette 3.6), Terraform >= 1.11 (1.17.3 current), AWS provider 6.75.x. Implementing tickets pin in lockfiles and update 11-tech-stack | plan-pins.md |
| P5 | Kept-done tickets | All 24 confirmed on origin/main (merged PR + closed issue). They stay `done`; spikes with demo or UNVERIFIED results (E2-T2, E2-T10, E11-T1, E12-T1, E12-T2, E12-T3) are history or inputs only | plan-git-check.md Part A |
| P6 | E0-T13 | Finishes as scoped; v3 CI deltas are E14-T10 | draft section 1 |
| P7 | E9-T1 | Its block was an arch gap (knob `LOG_MAX_FIELD_CHARS` had no config row). The row is added to 09 9.2.1; the failed test run was a missing venv, a builder matter | plan-git-check.md Part B |
| P8 | Epic keys | v3 lanes get new keys E14-E21; E0 stays. Kept tickets E2-T5, E9-T1, E8-T1 move into their lane folders with key unchanged | layout: keys never change |
| P9 | Old folders | E1-E13 move to `epic/_v2/` with `git mv` (history kept, files unchanged); every old ticket is mapped in [v2-ticket-map.md](v2-ticket-map.md) | ADR-053 |
| P10 | Slice files | The per-lane ticket tables above are the slices (no separate slice-<epic>.md); writers read them plus the named arch sections | token budget |
| P11 | Golden-gen timing | Connectors and golden-gen run locally against frozen interfaces, not after the skeleton smoke; keeps the critical path at the labelling chain | draft section 3 |

## 7. Conditional work

| Item | Condition | If it fails |
|---|---|---|
| CloudFront edge (E14-T7) | S-A1 passes | ALB HTTPS with imported self-signed cert; SPA served by the api |
| Lambda TTL layer 2 (E14-T12) | E14-T3 passes | layer-1 GitHub cron only, plus 2 Budgets |
| Kong plugin set (E2-T5) | S-K1 | fallback recorded in an ADR addendum |
| Citation field names (E15-T2) | S-C1 | D3 stays; fields adjusted in code |
| X-Ray export (E20-T2) | S-O1 | CloudWatch logs and metrics only |
| Athena + dbt-athena gold (E17-T9) | S-D1 | fallback recorded in an ADR addendum |
| Cognito claim, same email (E16-T4, E21-T1) | S-C2 | one firm per email |
| Langfuse erasure | OPEN in decision-v3 | excluded from the erasure promise (08 8.9) |

## 8. Not planned in v3

Kafka runtime, cells runtime, tenant move, multi-login, Bedrock live route, Kong ai-* and Enterprise plugins, Model Armor, ElastiCache/Valkey, Secrets Manager, NAT, Aurora, Redshift, Dagster, RDS Proxy, LIST partitions, semantic cache, signed deletion receipts and canary drill, reconciliation job, quarantine UI, private publisher items, any real client data (decision-v3 sections 1 and 3).
