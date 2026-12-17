# finadvisor: implementation plan (v3, AWS) - DRAFT for epic/plan.md

High level. Plan only: no ticket files are created here, and the build stays paused until Keshav says tickets are ready. Source of truth: `library/research/r5/decision-v3.md` (D1-D28, ADR-040..053; "decision-v3"), the v3 deep-dives (`arch/deep-dive/05`, `05-1`, `08`, `09`, `12`, `13`, `14`), `proposals/B-production.md` section 6 ("B6") and `design-frame.md`. This plan replaces the v2 / round-4 plan (14 epics E0-E13, 315 tickets); ADR-053 retires the v2 ticket plan (supersedes ADR-025). The v2 epic folders stay on disk as history until the planner rewrites them.

Rules: free option wins every tie (R5); nothing paid beyond the AWS free plan (us-east-1) and Langfuse Hobby; no GCP; Kafka runtime, cells runtime, multi-login, Bedrock live route, Kong ai-* and Enterprise plugins are out of scope (decision-v3 section 3, frame scope line).

## 1. Already done or in flight (kept)

Counted from `epic/*/tickets/*.md` frontmatter on 2026-12-14: 24 `done`, 3 `in_progress`, 1 `blocked`, 287 `todo` (315 files).

| Ticket | State | v3 status | Note |
|---|---|---|---|
| E0-T1 Langfuse SDK 5.x spike, T2 backend image from lock, T3 typed config, T4 retired-model check, T5 `/healthz` `/readyz`, T6 remove LiteLLM wiring, T7 remove LiteLLM/Kong from Terraform, T9 Alembic baseline + migrate, T10 vitest + frontend dev image, T11 compose, T12 unit/integration split, T15 test helpers | done | kept as done | T9 baseline is from v2 `schema.sql`; v3 schema changes land as new migrations in L-RAG (D13) |
| E0-T8 Langfuse v2 tracing replaced by SDK 5.x wrapper | in_progress (branched, edit then check) | kept, lane L-OBS | ADR-051 keeps the tracing fix first; capture off on sensitive spans, `mask_otel_spans` |
| E0-T13 CI rewrite: lockfile installs, service containers, all checks | in_progress (checking, fix loop 1) | kept, lane L-INFRA; finish as scoped | v3 deltas (PG17 + pgvector 0.8.1 service container, no Kafka container, terraform fmt/validate, tflint, checkov, replay smoke) become follow-up tickets (D17, deep-dive/14 14.3). ASSUMPTION: follow-ups, not a rewrite |
| E0-T14 trivy, gitleaks, pip-audit jobs | todo | kept, L-INFRA | OWASP LLM03 row in deep-dive/08 |
| E2-T1 X-RL-Key spike, T3 stub chat-api, T4 GCP gateway network Terraform, T10 Cloud Armor cost spike | done | history | T1, T4, T10 are GCP/Valkey results, no v3 work. T3 stub still usable for Kong tests |
| E2-T2 ai-proxy preserve spike | done | result superseded | R4: Kong never proxies `/v1/messages`; no ai-* plugins |
| E2-T5 fa-gateway Cloud Run service with Kong 3.9.4 image | in_progress (branched) | retarget to Kong 3.9.5 | decision-v3 R4 wins over 3.9.4. The Cloud Run service part has no v3 meaning: Kong is the `kong` container in ECS service `app` (D18, ADR-041). Finish the image + `kong.yml` part (strip ids, rate limit, size limit, correlation id, no-buffer SSE) at 3.9.5; ECS wiring belongs to L-INFRA |
| E8-T1 Vite + React 19 + TS scaffold | done | kept, L-UI | |
| E9-T1 structured JSON logging with redaction | blocked (fix loop 4, see builder state.md) | kept, L-OBS | matches D24; unblocking is a builder matter, not a design change |
| E11-T1 FCA API spike, T2 Cellar spike, T3 eCFR terms spike | done | kept as inputs | T2, T3 feed S3 (EUR-Lex) and S2 (eCFR) connectors; FCA is not in the D10 set, so T1 is history |
| E12-T1 Cloud SQL backup spike, T2 BigQuery time-travel spike | done | history | GCP only (ADR-047 supersedes ADR-029/030) |
| E12-T3 Langfuse trace-delete spike | done | input to an OPEN item | decision-v3 leaves Langfuse erasure open (deep-dive/08 8.9); its recorded result was not re-read |

## 2. Phases (D26, B6)

| Phase | Outcome | Gate |
|---|---|---|
| 0 Spikes (days 1-2, parallel, each <= half a day) | S-A1 CloudFront on the free plan, SSE through it, 30 s read timeout with 15 s pings; S-K1 Kong 3.9.5 SSE no-buffer and which OSS plugins load unlicensed; S-C1 `search_result` spec, Haiku/Sonnet 5.5 citation support, TTFT, rate tier, cache write cost; S-V1 Voyage latency, dim, free tier; S-O1 OTLP SigV4 to X-Ray from Python; S-D1 Athena + dbt-athena behaviour (erasure probe is plain Parquet, dev 7); S-C2 Cognito same email in two tenants and custom claim in the token. Plus the Lambda/EventBridge free-plan check (dev 5) | each result is an ADR addendum; a failed spike selects its recorded fallback |
| 1 Walking skeleton | `env-up` 1a-1g, `env-down` + `sweep`, JWT verify, RLS on all tables, S2 (eCFR Part 275) ingested, hybrid retrieval (dense + FTS + RRF, no rerank), `llm_gateway` v0, native-citation answer with citation verifier, SSE, Langfuse trace, Kong 3.9.5 plain proxy, CloudFront + ALB, existing SPA with Cognito login, 10-item recorded eval smoke. Excluded: rerank, gate calibration, S1/S3/S4, worker/outbox, Athena, X-Ray, WAF, judge, erasure | smoke green on a built env, then destroyed with sweep = 0 |
| 2 Quality core | S3/S4/S1 ingest, rerank, confidence gate, numeric gate, guard pipeline and injection sets, golden-gen, labelling batch 1 (150 core items), eval harness with paired stats, deterministic CI gate | >= 80 clusters; golden validator green |
| 3 LLMOps loop | judge calibration (150 labels), ladder run A0-A3, prompt mirror to Langfuse, online sampling + judge, SLO alarms, budget guard with S3 ledger, `eval-run` workflow, release gates enforced | release gate (13.6) passes on a certified env |
| 4 Data platform | worker + outbox relay + connector protocol, dbt/Athena gold, quarantine, erasure ledger + proof + drill, `reindex-drill`, cell-ready keys and 421 | erasure probe: 0 rows, no S3 key holds the id |
| 5 Later lanes | Kafka relay (D28 contract), Bedrock adapter (needs paid plan, only if R5 changes), agentic follow-up arm, WAF tuning, ADR-037 exploratory arms | none; optional |

## 3. Lanes (eight parallel epics, D26)

Lanes start after the skeleton interfaces are frozen: `GatewayRequest/Event`, `Retriever` result schema, SSE contract, eval report schema (B6). ASSUMPTION: lane epics replace the v2 epic ids; mapping in section 6.

| Lane (epic) | Owns | Phase 1 (skeleton) | Later | Arch |
|---|---|---|---|---|
| L-INFRA | Terraform bootstrap/core/app/edge, all workflows, Kong image and config, ALB/CloudFront/WAF, sweep | OIDC + PR CI (E0-T13, T14), bootstrap, `core`, `app` (3 containers), `edge`, `env-up` 1a-1g, `env-down` + `sweep` | TTL reaper layers, WAF flag, image cache, `reindex-drill` / `erasure-drill` workflows | 14, ADR-040, 041, 052 |
| L-GATEWAY | `llm_gateway`: adapters, cache layout, retry/breaker/degrade, budget guard + ledger, cassettes, Langfuse generation spans, SSE mapper | Anthropic adapter, `cache_control`, one retry, cost meter, cassettes, SSE mapper | tier degrade (Haiku 5.5, retrieval-only), rate limits, $25 hard stop, Bedrock stub flag-off | 12.3, ADR-043, 044 |
| L-RAG | schema + RLS + bitemporal, chunking, embeddings + generations, hybrid SQL, rerank, gate, `as_of`, answer cache, Cognito principal | v3 migrations, four roles, RLS FORCE on all tables, leak matrix, JWT verify + principal, S2 chunking, hybrid SQL, Voyage embed | rerank-3-lite, gate fit on golden set, Postgres answer cache, embedding generations, cell-ready keys + 421 | 05, 05-1, 12, ADR-042, 048, 049 |
| L-DATA | connectors, ingest worker, outbox, bronze/silver/quarantine, dbt-athena, erasure, drills | S2 committed-file connector, `ingest_jobs` run-task | S3, S4, S1 connectors (HTTP fetch, declared User-Agent, <= 10 req/s), worker + outbox relay, quarantine, Athena/Glue/dbt gold, embedding + bronze cache, erasure ledger + proof, D28 contract | 05, 05-1, ADR-046, 047 |
| L-EVAL | golden-gen, labelling CLI, judge, stats, `eval-run`, CI gates, report format | replay smoke harness (10 items first, 40 fixtures later), `local` target | 400-item golden set / 80 clusters, 150 verified, 150 judge labels, calibration, ladder A0-A3, exploratory arms, release gate | 13, ADR-050 |
| L-SAFE | guard pipeline, citation and numeric verifiers, injection and PII sets, OWASP map, refusal policy | citation verifier, Presidio input, disclaimer | numeric gate, injection heuristics, PII-out scan, ingest scan (with L-DATA), injection ASR sets | 08, 12.5, 12.7, ADR-045 |
| L-OBS | tracing, EMF metrics, alarms, dashboards, SLOs, unit sampler | Langfuse wrapper (E0-T8), JSON logs (E9-T1), one dashboard | OTel to X-Ray (S-O1), 4 alarms, 2 Budgets, unit counter and sampler, spend ledger export | 09, ADR-051 |
| L-UI | SPA auth, SSE client with sentence-gated rendering, citation UI | Cognito PKCE login, streamed cited answer (E8-T1 done) | `degraded` / `refusal` UI, disclaimer footer, citation panels | 12.8, 08 |

Done-when per lane is the "Done-checks" section of its deep-dive (12.13, 13.10, 14.10, 9.10, 5.16) plus frame numbers: TTFT p50 < 2.0 s, p95 < 3.5 s; retrieval p95 < 600 ms; rerank p95 < 700 ms; full answer p95 < 8 s; LLM mean <= $0.03; build <= 60 min; destroy <= 25 min; sweep 0 env-tagged and 0 untagged.

## 4. Dependencies

```mermaid
flowchart LR
  S0["Phase 0 spikes"] --> CI["E0-T13 CI + OIDC"]
  CI --> INF["L-INFRA stacks"]
  CI --> RAG["L-RAG schema, RLS, S2"]
  CI --> GW["L-GATEWAY v0"]
  INF --> SK["Skeleton smoke green"]
  RAG --> SK
  GW --> SK
  SK --> ING["S1/S3/S4 ingest"]
  ING --> GG["golden-gen"]
  GG --> HV["human span-verify"]
  HV --> JO["~150 judge outputs"]
  JO --> HJ["human judge labels"]
  HJ --> CAL["calibration + ladder"]
  CAL --> REL["release gates"]
  SK --> LANES["lanes: DATA, SAFE, OBS, UI, EVAL"]
  LANES --> REL
```

Lane dependencies (after the interface freeze): L-EVAL ladder needs L-RAG rerank and L-DATA corpus; L-SAFE numeric gate needs L-GATEWAY citation events; L-OBS alarms need the L-INFRA `app` stack; L-DATA erasure needs L-RAG schema and L-INFRA run-task roles; L-UI needs the frozen SSE contract and the L-INFRA edge.

## 5. Critical path

Unit: a serial stage is a step that cannot start until the previous one finishes. No calendar durations are decided for engineering work; the only decided durations are the human labelling hours (R2: ~10-11 h total).

**v2 plan (round 4): 9 serial epic stages.** From its epic order and dependency graph: E0 -> E1 -> E3 (or E5 -> E6) -> E4 -> E11 -> E12 -> E13 (move-tenant ticket) -> E8 -> E10, with E10 (deploy, demo-up/down, destroy) last. 9 of 14 epics sit on the longest chain; the golden set was 200 real items with 39-56 h labelling (ADR-037).

**v3 plan: 6 serial stages** (B6 critical path regrouped):
1. CI + OIDC (E0-T13), with phase-0 spikes in parallel.
2. Skeleton: core/app stacks, S2 ingest, `llm_gateway` v0 + hybrid retrieval, smoke green (L-INFRA, L-RAG, L-GATEWAY in parallel; destroy + sweep inside).
3. S1/S3/S4 ingest (>= 80 clusters), then golden-gen.
4. Human span-verify of 150 items (~6 h, serial human).
5. ~150 judge outputs, then human judge labels (~3-4 h, serial human).
6. Calibration pass, ladder run, release gates.

Length: 6 stages vs 9. Stages 4-5 are the human labelling chain (~10-11 h) that decision-v3 names the longest serial item; all other lanes run beside it. Destroy + sweep moves from the last v2 stage into stage 2. If labelling is late, the ladder and retrieval metrics (no judge) still run (13.9). Schedule the verify batch right after golden-gen and the judge-label batch right after phase 2 (B6).

## 6. Mapping from the v2 epics (bookkeeping, ASSUMPTION)

| v2 epic | v3 home | Note |
|---|---|---|
| E0 Foundation | E0 (carried) | tickets in section 1 |
| E1 Identity and tenancy | L-RAG (RLS, roles, principal), L-INFRA (Cognito) | Identity Platform parts dropped (ADR-042) |
| E2 Gateway and edge | L-INFRA | Kong 3.9.5 only; Valkey, Cloud Armor, private DNS dropped |
| E3 Retrieval v2 | L-RAG | partitions deferred (ADR-049) |
| E4 Agent and guardrails | L-GATEWAY, L-SAFE, L-RAG | fixed workflow, no tool loop (ADR-044) |
| E5 Kafka platform | phase 5 later lane, D28 contract | outbox in L-DATA |
| E6 ETL and data engineering | L-DATA | Dagster dropped (ADR-046) |
| E7 Evaluation | L-EVAL | ADR-050 |
| E8 Frontend | L-UI | |
| E9 Observability and SLOs | L-OBS | ADR-051 |
| E10 Cloud deploy and operations | L-INFRA | pulled into the skeleton (ADR-052) |
| E11 Real data onboarding and versioning | L-DATA, L-RAG | public corpus S1-S4 (D10), bitemporal (D13) |
| E12 Data lifecycle and deletion | L-DATA | lighter variant (ADR-047) |
| E13 Regional cells and multiple logins | L-RAG (cell-ready keys, 421 only) | runtime and multi-login deferred (ADR-049) |

## 7. Conditional work

| Item | Condition | If it fails |
|---|---|---|
| CloudFront edge (dev 3, D22) | S-A1 passes | ALB HTTPS with imported self-signed cert; SPA served by the api |
| Lambda layer-2 TTL reaper (dev 5, D25) | Lambda + EventBridge pass the free-plan spike | layer-1 GitHub cron only, plus 2 Budgets |
| Kong plugin set (D22) | S-K1: rate-limiting, request-size-limiting, correlation-id, request-transformer load unlicensed | fallback recorded in an ADR addendum (not decided here) |
| Citation field names (D3) | S-C1 reads the spec | decision-v3 D3 stays; fields adjusted in code |
| X-Ray export (D24) | S-O1 | CloudWatch logs and metrics only |
| Athena + dbt-athena gold (D14) | S-D1 | fallback recorded in an ADR addendum (not decided here) |
| Cognito claim, same-email check | S-C2 | one firm per email; no effect on v3 |
| Langfuse erasure | OPEN in decision-v3 | excluded from the erasure promise (deep-dive/08 8.9) |

dev 3 and dev 5 tickets are not created until their spike result is recorded.

## 8. Not planned in v3

Kafka runtime, cells runtime, tenant move, multi-login, Bedrock live route, Kong ai-* and Enterprise plugins, Model Armor, ElastiCache/Valkey, Secrets Manager, NAT, Aurora, Redshift, Dagster, RDS Proxy, LIST partitions, semantic cache, signed deletion receipts and canary drill, reconciliation job, quarantine UI, private publisher items, any real client data (decision-v3 sections 1 and 3; B section 8).

## 9. Hand-off to the planner

When Keshav releases the pause: the planner installs this as `epic/plan.md`, turns lanes and phases into fewer, larger tickets (r5-Q6) as Markdown ticket files, reuses the done and in-flight tickets above by key, retargets E2-T5 to Kong 3.9.5, and rebuilds GitHub board #7. This file creates no tickets.
