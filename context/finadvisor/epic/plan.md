# finadvisor: implementation plan (v3.4, AWS)

re-planned 2026-12-20 for the pruned master (Fin-E0T16); v3.1 on 2026-12-25 (OpenAI only, every model call through Kong, decisions D29-D40, ADR-054..057); v3.2 on 2026-12-26 (a demo and a prod profile, Valkey, a budget per tenant, decisions D41-D50, ADR-058..067; 12 new tickets, 111 in total); v3.3 on 2026-12-27 (Kong internal only, everything as code, ADR-068..077; 130 tickets); v3.4 on 2026-12-27 (code first, end-to-end demo last, separate frontend, one workflow per job, ADR-078, ADR-079; 10 epics, 150 tickets)

Binding plan for the v3.3 architecture with the v3.4 order (ADR-078, ADR-079). It replaces the v2 / round-4 plan (14 epics E0-E13, 315 tickets); ADR-053 retires that plan (supersedes ADR-025). The build stays paused until Keshav releases it.

Sources: [decision-v3](../library/research/r5/decision-v3.md) (D1-D28, ADR-040..053), [decision-v3.1](../library/research/r5/decision-v3.1.md) (D29-D40, ADR-054..057), [decision-v3.2](../library/research/r5/decision-v3.2.md) (D41-D50, ADR-058..067), [decision-v3.3](../library/research/r6/decision-v3.3.md) (ADR-068..077), [decision-v3.4](../library/research/r6/decision-v3.4-build-first-demo-last.md), [architecture.md](../arch/architecture.md), the v3 deep-dives `arch/deep-dive/04`, `05`, `05-1`, `06`, `07`, `08`, `09`, `11`, `12`, `13`, `14`, `15`, `16`, `17`, and the review of the old plan [r5 synthesis](../library/research/r5/synthesis.md). Draft: `memory/workflows/wf-20261213-1421-3a8e/plan-v3-draft.md`.

Rules: free option wins every tie (R5); the demo profile pays nothing beyond the AWS free plan (us-east-1), Langfuse Hobby and prepaid OpenAI credit under monthly budgets per tenant that add up to $25; the prod profile is paid (a separate AWS account on the Paid plan, Langfuse Core) and only the Production phase builds it; no GCP. Out of scope: Kafka runtime, cells runtime, tenant move, multi-login, Kong Enterprise and AI-licence plugins; Anthropic, Voyage and Bedrock are removed as providers (section 8).

## 1. Epics are lanes

Ten epics, 150 tickets. **Code first, demo last:** `E0` to `E8` are code, `E9` is the end-to-end demo. `E0` (carried foundation) and `E1` are done. Epics are built strictly one at a time in number order; E2 is active. E9-T1..T6 are the demo. E9-T7..T11 are production, paid, and the demo does not wait for them. The lane of a ticket is its `epic`.

| Epic | Lane | Folder | Owns | Arch |
|---|---|---|---|---|
| E0 | L-FOUND | `E0-foundation` | carried v2 foundation: 12 done, CI rewrite, scanners, Langfuse wrapper | 14.3, 09.1, ADR-051, ADR-052 |
| E1 | L-RAG | `E1-rag-core` | schema + RLS + bitemporal, roles, JWT + principal, embeddings, hybrid SQL, rerank, gate, answer cache, cell-ready keys | 05, 05-1, 12.11, 08.2, ADR-042, 048, 049 |
| E2 | L-GATEWAY | `E2-llm-gateway` | coverage gate and backend CI (`ci-backend.yml`, `ci-compose.yml`, `ci-security.yml`, `ci-kong.yml`), Kong model egress `/llm/*`, `langfuse-tracer` plugin, `llm_gateway`, OpenAI embeddings and luna rerank, answer workflow, retry/breaker/degrade and shed ladder, budgets per tenant, Valkey (answer cache, request limits, resume stream), cassettes, SSE mapper, conversation and feedback routes | 04.13, 06.1, 06.5, 09.5, 12.2-12.4, 12.6, 12.8-12.10, 12.15, 14, ADR-054..058, 060..063, 079 |
| E3 | L-UI | `E3-spa` | the React app in `frontend/`, separate from the backend: module borders, `ci-frontend.yml`, API contract and typed client, design system, app shell and `config.json`, Cognito PKCE login, SSE client, cited answer, degraded/refusal UI, conversations and feedback, monitoring, own container, Playwright | 17, 12.8, 08.2, 08.8, ADR-078 |
| E4 | L-DATA | `E4-data-platform` | connectors S1-S4, ingest run-task, outbox relay, bronze/silver/quarantine, dbt-athena, erasure; prod: erasure replay, retention | 05.5-05.7, 05-1 5.15, ADR-046, 047, 065, 067 |
| E5 | L-EVAL | `E5-evaluation-llmops` | replay harness and `eval-smoke.yml`, golden-gen, labelling, judge, stats, ladder, release gate, online eval, prompt mirror | 13, ADR-050 |
| E6 | L-SAFE | `E6-safety` | source and quote verifiers, numeric gate, input/output guards, injection and PII sets, refusal, OWASP map | 08, 12.5, 12.7, ADR-045 |
| E7 | L-INFRA | `E7-infra-and-delivery` | demo profile: Terraform bootstrap/core/jobs/app/edge and github, `ci-infra.yml`, `infra.yml`, `env-up.yml`, `env-down.yml`, `index.yml`, `eval-run.yml`, `deploy-backend.yml`, `deploy-frontend.yml`, `deploy-demo`, `drift.yml`, `fa-kong` service image, ALB/CloudFront/WAF, sweep, TTL | 07.0, 14, 15, 16, 08.3, ADR-040, 041, 052, 054, 059, 064..066, 079 |
| E8 | L-OBS | `E8-observability` | JSON logs, OTel/X-Ray, EMF metrics, alarms, Langfuse unit budget, spend export, readiness; then production code (prod account, stacks, deploy, ops, restore action, load script) and last Kubernetes | 09, ADR-051, 066 |
| E9 | L-DEMO | `E9-end-to-end-demo` | no feature code: full local run, AWS demo bring-up and smoke, live observability, live evaluation and release gate, drills, recording; then the paid production runs | 14, 13 |

E2 depends only on E0, E1 and E2 and runs in docker compose (with the Valkey container); no E2 ticket needs AWS. A missing OpenAI key gets a stub upstream or cassette, and live numbers are then marked UNVERIFIED. Interface freezes: `GatewayRequest/GatewayEvent` (E2-T6), `Retriever` result schema (E1-T6, done), SSE contract (E2-T11), eval report schema (E5-T2).

### Code first (E0 to E8)

- A code ticket closes on unit tests, integration tests and static proof (Terraform plan tests, actionlint, script tests). It needs no deployed AWS environment. Each ticket has a "Tests" list.
- Exceptions: the spikes E4-T1, E7-T1, E7-T2 and E8-T1 use a sandbox account, and evaluation in E5 uses real OpenAI calls through the local Kong.
- Integration tests use real Postgres, Valkey and Kong in containers with a stub OpenAI.
- Coverage gate in CI (the limits are an ASSUMPTION; the E2 coverage gate ticket measures the present value first): backend 80% of lines, 90% of changed lines in a PR, frontend 80% from E3-T1. A limit never goes down.
- A defect found in E9 is a fix PR with a regression test in the epic that owns the code; then the E9 step runs again.

### Frontend and backend (ADR-078)

Two applications, `frontend/` and `backend/`, with no shared code. Each has its own dependencies, tests, coverage, CI and version; they are built as separate artifacts, and deployed and rolled back separately. They talk only through REST and SSE on `/v1/*`, fixed by a committed OpenAPI file and SSE JSON Schemas. The api supports the present and the previous frontend version, so each side deploys alone, in any order. In AWS the frontend is static files on S3 behind CloudFront; locally it is its own container.

### Workflows (ADR-079)

One workflow for one job ([14](../arch/deep-dive/14-delivery-workflows.md)). PR checks: `ci-backend.yml`, `ci-frontend.yml`, `ci-kong.yml`, `ci-infra.yml`, `ci-security.yml`, `ci-compose.yml`, `eval-smoke.yml`. Indexing: `index.yml`. Evaluation: `eval-run.yml`. Deploy: `deploy-backend.yml`, `deploy-frontend.yml`, one side each, only with a green gate report. Indexing, evaluation and deploy do not call each other. Unit and integration tests pass before a merge to `master` and `main`; a merged branch is deleted.

## 2. Phases (D26)

Phases group outcomes; the build order is the epic order (E0 to E9). The gates of phases 0 to 4 are tests and static proof; every check on a built environment is in E9.

| Phase | Outcome | Gate | Tickets |
|---|---|---|---|
| 0 Spikes | S-K1 (model part), S-L1, S-E1, S-A1, S-O1, S-D1, Lambda free-plan check; S-C2 done, S-V1 closed as obsolete | each result is an ADR addendum; a failed spike selects its recorded fallback | E2-T1, E2-T2, E7-T1, E7-T2, E4-T1, E8-T1 (done: E1-T1, E1-T12) |
| 1 Walking skeleton (first slice) | env-up, env-down + sweep, JWT, RLS on all tables, S2 ingested, hybrid retrieval, Kong model egress `/llm/*`, `llm_gateway` v0, OpenAI embeddings and luna rerank, cited answer + source and quote verifier, SSE with resume from Valkey, answer cache in Valkey, request limits per user and tenant, Langfuse trace, internal Kong service, CloudFront + ALB, frontend login, 10-item eval smoke | integration tests on the local stack and Terraform plan tests green; live proof: E9-T2 | section 3; E2-T5, E2-T8..T11, E2-T14, E2-T15, E3-T5, E3-T7 and the code dependencies of E9-T2 |
| 2 Quality core | S3/S4/S1 ingest, rerank, gate, numeric gate, guards, injection/PII sets, golden-gen, span-verify batch, stats | >= 80 clusters; golden validator green | E1-T7, T8; E4-T3..T6, E4-T8, E4-T10; E5-T3..T5, T8; E6-T3..T6 |
| 3 LLMOps loop | judge labels + calibration, ladder A0-A3, prompt mirror, online judge, alarms, budgets per tenant, `eval-run.yml`, release gate | release gate (13.6) code and tests green; the gate on a built env is E9-T4 | E5-T6, E5-T7, E5-T9..T13, E7-T19; E2-T12, E2-T13; E6-T7; E8-T2..T7; E3-T9, E3-T13; E7-T20, E7-T21, E7-T22, E7-T23 |
| 4 Data platform | outbox relay, dbt/Athena gold, erasure ledger + proof + drill, `reindex-drill`, cell-ready keys + 421 | erasure tests green; the live probe (0 rows, no S3 key holds the id) is in E9-T5 | E4-T7, E4-T9, E7-T24; E7-T25; E1-T9, T10, T11 |
| Production code | prod profile: separate AWS account, 2 zones, Multi-AZ RDS, ElastiCache Valkey, approved deploy, 14 alarms, erasure replay and retention | plan tests, actionlint and script tests green | E4-T11, E8-T8..T24 |
| Demo | full local run, then the demo on AWS: smoke, live traces and alarms, evaluation and release gate, drills, recording | E9-T2 smoke green and sweep = 0 after destroy; E9-T4 gate green; E9-T6 recording | E9-T1..T6 |
| Production runs (paid) | first deploy, domain cutover, restore drill, load test, rollback drill; the demo does not wait for them | restore drill (E9-T9), load test (E9-T10) and rollback drill (E9-T11) pass before launch | E9-T7..T11 |
| 5 Later lanes | Kafka relay (D28), agentic arm, WAF tuning, ADR-037 exploratory arms | optional; no tickets in v3 | none |

## 3. Tickets by lane

Size: S = half a day, M = one day (used for the critical path; no L). Title, size and dependencies are copied from the ticket frontmatter. Slice 1 = E2; `done` marks closed tickets. Kept tickets keep their key and history.

### E0 L-FOUND
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E0-T1 | Spike: confirm Langfuse Cloud accepts SDK 5.x with masking | S | - | done |
| E0-T2 | Build the backend image from poetry.lock with dev and runtime stages | M | - | done |
| E0-T3 | One typed config that fails boot on missing secrets | M | - | done |
| E0-T4 | Add a retired-model check for configured model ids | S | E0-T3 | done |
| E0-T5 | Add /healthz and /readyz with database and model checks | S | E0-T3, E0-T4 | done |
| E0-T6 | Remove LiteLLM and Kong wiring; call Anthropic directly | M | E0-T3 | done |
| E0-T7 | Remove LiteLLM and Kong resources from Terraform | S | E0-T6 | done |
| E0-T8 | Replace Langfuse v2 tracing with an SDK 5.x wrapper | M | E0-T1, E0-T3, E0-T6 | done |
| E0-T9 | Alembic baseline from schema.sql and the migrate entrypoint | M | E0-T2, E0-T3 | done |
| E0-T10 | Add vitest and a frontend dev image | S | - | done |
| E0-T11 | Rewrite docker compose with healthchecks and env-driven host ports | M | E0-T2, E0-T5, E0-T6, E0-T9, E0-T10 | done |
| E0-T12 | Split unit and integration tests and add a dependency start script | M | E0-T3, E0-T9, E0-T11 | done |
| E0-T13 | Rewrite CI: lockfile installs, service containers, all checks | M | E0-T2, E0-T4, E0-T6, E0-T9, E0-T10, E0-T12 | done |
| E0-T14 | Add trivy, gitleaks and pip-audit jobs that fail the PR | M | E0-T2, E0-T10, E0-T13 | done |
| E0-T15 | Add test helpers: VCR replay, race harness, Kafka-off | M | E0-T11, E0-T12 | done |
| E0-T16 | Remove v2 application code from master; keep the E0 foundation | M | E0-T3, E0-T5, E0-T8, E0-T9, E0-T11, E0-T13, E0-T14, E0-T15 | done |

### E1 L-RAG
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E1-T1 | Spike S-V1: measure Voyage embed latency, dim and free tier | S | - | done |
| E1-T2 | Add v3 Alembic migrations: tenants, bitemporal chunks, indexes | M | E0-T13, E0-T16 | done |
| E1-T3 | Create four DB roles, FORCE RLS on every table, leak matrix | M | E1-T2 | done |
| E1-T4 | Verify Cognito JWTs with PyJWT and set the tenant session | M | E1-T3, E1-T12 | done |
| E1-T5 | Add Voyage voyage-4 embed client with sha256 embedding cache | S | E1-T1, E1-T2 | done |
| E1-T6 | Build hybrid dense+FTS RRF retrieval and freeze the Retriever schema | M | E1-T3, E1-T4, E1-T5 | done |
| E1-T7 | Add rerank-3-lite top-6 with 700 ms timeout and RRF fallback | M | E1-T6 | done |
| E1-T8 | Add confidence gate with thresholds fitted on the golden set | M | E1-T7, E5-T3 | done |
| E1-T9 | Add Postgres answer cache with exact sha256 key and 24 h TTL | S | E1-T6 | done |
| E1-T10 | Add embedding generations with active-pointer switch and rollback | S | E1-T5 | done |
| E1-T11 | Add cell-ready id keys and 421 on wrong cell | S | E1-T4 | done |
| E1-T12 | Spike S-C2: Cognito same email in two tenants, custom claim | S | - | done |

### E2 L-GATEWAY
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E2-T1 | Spike S-K1: Kong 3.9.5 model egress without a licence | S | - | yes |
| E2-T2 | Spikes S-L1 and S-E1: answer, embed and rerank through Kong | M | E2-T1 | yes |
| E2-T3 | Split CI into backend, security and compose workflows with gates | M | - | yes |
| E2-T4 | Add the coverage gate and E9 to the epic order | S | E2-T3 | yes |
| E2-T5 | Add Kong model egress routes /llm/* to the compose stack | M | E2-T1, E2-T2, E2-T3 | yes |
| E2-T6 | llm_gateway v0: frozen types and OpenAI adapter through Kong | M | E2-T2, E2-T5 | yes |
| E2-T7 | Cost meter, llm_ledger appends and OpenAI replay cassettes | S | E2-T6 | yes |
| E2-T8 | Replace Voyage embeddings with OpenAI embeddings through Kong | M | E2-T7 | yes |
| E2-T9 | Replace Voyage rerank with luna scoring through Kong | M | E2-T8 | yes |
| E2-T10 | Add Valkey to compose and CI, and move the answer cache to it | M | E2-T3 | yes |
| E2-T11 | Build the answer workflow and SSE mapper with the eight events | M | E2-T6, E2-T9, E2-T10 | yes |
| E2-T12 | Circuit breaker, terra to luna to retrieval-only, concurrency slot | M | E2-T6, E2-T11 | yes |
| E2-T13 | Per-tenant monthly budgets and ledger export | M | E2-T7, E2-T11, E2-T8, E2-T9 | yes |
| E2-T14 | Limit requests per user and tenant in the api | S | E2-T11, E2-T10 | yes |
| E2-T15 | Add the langfuse-tracer Kong plugin for one generation per model call | M | E2-T5, E2-T7 | yes |
| E2-T16 | Add the api edge middleware: header strip, body limit, fuse, request id | M | E2-T11, E2-T14 | yes |
| E2-T17 | Add the api routes for conversations and feedback | M | E2-T11, E2-T16 | yes |

### E3 L-UI
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E3-T1 | Scaffold the React app with modules, import rules, coverage and its own CI job | M | E0-T16, E2-T3, E2-T4 |  |
| E3-T2 | API contract: OpenAPI and SSE schemas, typed client, breaking-change check, mock api | M | E3-T1, E2-T11, E2-T16, E2-T17 |  |
| E3-T3 | Design system: tokens, base components, accessibility tests | M | E3-T1 |  |
| E3-T4 | App shell: routes, layout, error boundary, config.json at run time | M | E3-T3 |  |
| E3-T5 | Cognito login with PKCE, tokens in memory | M | E3-T2, E3-T4, E1-T12 |  |
| E3-T6 | API client layer: token, error codes, retry rules, query cache | M | E3-T2, E3-T5 |  |
| E3-T7 | SSE client with sentence-gated rendering | M | E3-T2, E3-T6, E2-T11 |  |
| E3-T8 | Cited answer UI: sanitized markdown, citation panels | M | E3-T3, E3-T7 |  |
| E3-T9 | Degraded, refusal and error UI, footers | S | E3-T8, E2-T12 |  |
| E3-T10 | Conversations: list, open, delete; feedback on an answer | M | E3-T6, E3-T8, E3-T9, E2-T17 |  |
| E3-T11 | Frontend monitoring: errors, page speed, request id link to backend traces | M | E3-T6, E3-T7, E3-T9 |  |
| E3-T12 | Frontend container and compose service | M | E3-T4, E3-T2 |  |
| E3-T13 | Playwright: login, streamed answer, refusal, 401, history, accessibility | M | E3-T5, E3-T9, E3-T10, E3-T12 |  |

### E4 L-DATA
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E4-T1 | Spike S-D1: Athena + dbt-athena and plain-Parquet erasure probe | S | - |  |
| E4-T2 | S2 eCFR Part 275 committed-file connector and ingest run-task | M | E1-T2, E1-T5, E2-T8, E2-T13 |  |
| E4-T3 | Connector protocol, HTTP fetch base, bronze sha256 and silver layers | M | E4-T2 |  |
| E4-T4 | S3 EUR-Lex connector | M | E4-T3 |  |
| E4-T5 | S4 legislation.gov.uk connector | M | E4-T3 |  |
| E4-T6 | S1 SEC 497K fund prospectus connector, 50-fund sample | M | E4-T3 |  |
| E4-T7 | Worker outbox relay (SKIP LOCKED) and the D28 contract | M | E4-T3, E2-T11, E2-T10 |  |
| E4-T8 | Quarantine table and Pandera silver validation | S | E4-T3 |  |
| E4-T9 | Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage | M | E2-T3, E4-T1, E4-T3, E4-T8 |  |
| E4-T10 | Three synthetic firms overlay: tier, jurisdiction, honeytokens | S | E1-T3, E2-T13, E4-T3 |  |
| E4-T11 | Delete old messages and published outbox rows in batches | S | E4-T7 |  |

### E5 L-EVAL
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E5-T1 | Build replay smoke harness: local target, 40 items, 0 live calls | M | E2-T3, E3-T1, E2-T7, E1-T6 |  |
| E5-T2 | Add env target and freeze the eval report schema | S | E5-T1 |  |
| E5-T3 | Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong | M | E4-T4, E4-T5, E4-T6, E4-T10, E5-T2 |  |
| E5-T4 | Build labelling CLI: span-verify and judge-label modes | M | E5-T2 |  |
| E5-T5 | HUMAN: span-verify 150 core golden items (~6 h) | M | E5-T3, E5-T4 |  |
| E5-T6 | Run the judge over 150 system outputs with gpt-6.2-sol | S | E5-T5 |  |
| E5-T7 | HUMAN: label 150 judge outputs (~3-4 h) | M | E5-T6 |  |
| E5-T8 | Build stats module: paired, cluster-aware, Holm m=3 | M | E5-T2 |  |
| E5-T9 | Calibrate judge: TPR and TNR >= 0.8 on 150 labels | M | E5-T7, E5-T8 |  |
| E5-T10 | Run the retrieval ladder A0-A3 with paired stats | M | E5-T9, E1-T7, E1-T8, E4-T10 |  |
| E5-T11 | Add the per-tenant exact-scan check, the C3 run and the C5 arm | M | E5-T10, E1-T7, E1-T8, E4-T10 |  |
| E5-T12 | Add online sampling and judge scoring on messages | S | E5-T9, E4-T7, E4-T9, E2-T13, E2-T17 |  |
| E5-T13 | Make prompts Git-canonical with best-effort Langfuse mirror | S | E2-T15, E4-T9, E5-T12 |  |

### E6 L-SAFE
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E6-T1 | Citation verifier bound to source labels and quotes | M | E2-T6, E2-T10, E2-T11 |  |
| E6-T2 | Input guard: Presidio, injection heuristics, spotlighting, disclaimer | M | E0-T13, E2-T11, E5-T1, E5-T13 |  |
| E6-T3 | Numeric gate: every number must appear in cited text | M | E6-T1, E2-T11 |  |
| E6-T4 | Sentence-buffered PII-out scan | S | E2-T11, E6-T1, E6-T2 |  |
| E6-T5 | Ingest scan into quarantine | S | E4-T8, E6-T2 |  |
| E6-T6 | Injection ASR and PII eval sets with per-guard report | M | E5-T2, E6-T2, E6-T3, E6-T4, E6-T5 |  |
| E6-T7 | Refusal policy, role policy, licence footers, OWASP map test | S | E6-T1, E6-T2, E6-T3, E6-T4, E6-T5 |  |

### E7 L-INFRA
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E7-T1 | Spike S-A1: CloudFront free plan, SSE and 30 s read timeout | S | - |  |
| E7-T2 | Spike: Lambda and EventBridge inside the AWS free plan | S | - |  |
| E7-T3 | Terraform bootstrap stack: state, ECR, OIDC roles, budgets | M | E0-T13, E2-T3 |  |
| E7-T4 | Add terraform/github and the scheduled drift workflow | M | E7-T3 |  |
| E7-T5 | PR CI v3 deltas: PG17 service, IaC checks, no Kafka | M | E0-T13, E7-T3, E2-T5 |  |
| E7-T6 | Terraform core: VPC, RDS PG17, buckets, Cognito, SSM, ECS cluster | M | E7-T3, E4-T9 |  |
| E7-T7 | Terraform core: IAM roles, security groups and log groups | M | E7-T6 |  |
| E7-T8 | Make fa-kong a service image: status 8100 and graceful stop | M | E2-T5, E2-T15 |  |
| E7-T9 | Terraform jobs: task definitions for run-task jobs | M | E7-T7, E7-T8, E4-T2, E2-T10 |  |
| E7-T10 | Terraform core: both ALBs, listeners and rules | S | E7-T7 |  |
| E7-T11 | Terraform app: demo api and kong services | M | E7-T8, E7-T9, E7-T10, E2-T16, E4-T7 |  |
| E7-T12 | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client | M | E7-T1, E7-T10, E7-T11, E3-T12 |  |
| E7-T13 | Add the build, migration and indexing workflows | M | E7-T9, E7-T12, E4-T10 |  |
| E7-T14 | Add env-up and the first deploy workflows | M | E7-T13, E7-T11, E7-T12 |  |
| E7-T15 | Add the Cognito demo users and the release manifest | S | E7-T13, E7-T14 |  |
| E7-T16 | Add jobs schema-check with a committed schema fingerprint | M | E7-T7, E7-T9, E7-T13 |  |
| E7-T17 | env-down and sweep: destroy in order, prove zero leftovers | M | E7-T13, E7-T14, E7-T15 |  |
| E7-T18 | Structured JSON logging with redaction processor | M | E2-T16 |  |
| E7-T19 | Add release gate, eval-run workflow and deterministic CI gate | M | E5-T10, E7-T14, E7-T15 |  |
| E7-T20 | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed | S | E7-T17, E7-T2 |  |
| E7-T21 | Add the backend deploy with rollback | M | E7-T13, E7-T14, E7-T15, E7-T16, E7-T17, E7-T19 |  |
| E7-T22 | Add the frontend deploy, its rollback and the contract check | M | E7-T21, E3-T2 |  |
| E7-T23 | Add the smoke script and the smoke check step of _deploy | M | E7-T14, E7-T15, E7-T21, E7-T22, E2-T11, E2-T15, E4-T10 |  |
| E7-T24 | Erasure ledger, erase_subject, proof and drill | M | E4-T9, E1-T3, E7-T7, E4-T7, E7-T9 |  |
| E7-T25 | reindex-drill and erasure-drill workflows | M | E7-T13, E1-T10, E4-T10, E7-T24, E7-T16, E7-T9, E7-T11 |  |

### E8 L-OBS
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E8-T1 | Spike S-O1: OTLP with SigV4 to X-Ray from Python | S | - |  |
| E8-T2 | OTel tracing to X-Ray with ADOT then logs-only fallback | M | E8-T1, E2-T15, E7-T11 |  |
| E8-T3 | EMF metrics (15 names, 10 in demo) and one dashboard | M | E3-T11, E7-T18, E7-T11 |  |
| E8-T4 | Four CloudWatch alarms and SLO checks to the SNS topic | M | E8-T3 |  |
| E8-T5 | Langfuse unit counter and sampler for the Hobby budget | S | E0-T8, E5-T12 |  |
| E8-T6 | Spend ledger export and preflight check at env-down | S | E2-T13, E7-T17, E8-T5 |  |
| E8-T7 | readyz v3 checks: RLS, pgvector, keys, verifier, JWKS | S | E1-T3, E1-T4, E1-T5 |  |
| E8-T8 | Replay erasures from S3 after a database restore | S | E7-T24, E8-T7 |  |
| E8-T9 | Create the prod AWS account stack, roles and image repos | M | E7-T3, E7-T13 |  |
| E8-T10 | Add the prod destroy guard and drift check | S | E8-T9, E7-T4, E7-T17 |  |
| E8-T11 | Terraform dns-prod: zone and certificates | S | E8-T9 |  |
| E8-T12 | Terraform prod core: network, RDS Multi-AZ and Valkey | M | E7-T6, E7-T10, E8-T9 |  |
| E8-T13 | Terraform prod core: secrets, roles, jobs and the schema-check schedule | M | E7-T7, E7-T9, E7-T16, E8-T12, E7-T24, E8-T8, E8-T11 |  |
| E8-T14 | Add the infra-prod workflow with approval | M | E7-T12, E8-T10, E8-T11, E8-T13 |  |
| E8-T15 | Terraform prod app: three services in 2 zones with autoscaling | M | E7-T8, E7-T11, E8-T3, E8-T13, E8-T14 |  |
| E8-T16 | Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling | M | E8-T3, E8-T4, E8-T5, E8-T12, E8-T15 |  |
| E8-T17 | Promote images to prod: copy by digest, compare, sign, verify | M | E7-T19, E7-T21, E8-T9 |  |
| E8-T18 | Add deploy-prod: approval, gate check, alarm rollback, smoke | M | E7-T9, E7-T19, E7-T21, E7-T22, E7-T23, E8-T14, E8-T15, E8-T16, E8-T17 |  |
| E8-T19 | Add the weekly-digest job: rescan images, check that digests exist | S | E8-T9, E8-T18 |  |
| E8-T20 | Add the ops-prod workflow with tenant, user and ingest jobs | M | E7-T9, E7-T25, E8-T18, E4-T2, E4-T10 |  |
| E8-T21 | Prod cutover code: app domain, Cognito callback and edge test script | M | E7-T12, E8-T11, E8-T14, E8-T15, E8-T18, E8-T20 |  |
| E8-T22 | Add the prod restore action: restore, replay, switch | M | E8-T8, E8-T12, E8-T13, E8-T15, E8-T20 |  |
| E8-T23 | Sync Langfuse datasets, score configs and model prices from git | S | E2-T15, E8-T13, E8-T14 |  |
| E8-T24 | Add the stub OpenAI and the load test script | M | E2-T3, E2-T12, E2-T13, E2-T14, E2-T16, E8-T18, E8-T20, E8-T21 |  |
| E8-T25 | Add the kustomize base and the kind CI job | M | E2-T5, E2-T10, E2-T16, E4-T7, E7-T5, E7-T8 |  |

### E9 L-DEMO
| Key | Title | Size | Depends on | Slice 1 |
|---|---|---|---|---|
| E9-T1 | Run the full stack locally: all tests, coverage and Playwright with real OpenAI | M | E2-T4, E2-T5, E2-T7, E2-T15, E2-T17, E3-T12, E3-T13, E4-T9, E4-T10, E4-T11, E5-T1, E5-T13, E6-T2, E6-T7, E7-T25, E8-T4, E8-T23, E8-T24 |  |
| E9-T2 | Bring up the demo on AWS, run the smoke test, destroy, prove nothing is left | M | E9-T1, E7-T3, E7-T4, E7-T13, E7-T14, E7-T15, E7-T16, E7-T17, E7-T20, E7-T23, E8-T4, E8-T7 |  |
| E9-T3 | Check traces, metrics, logs, alarms, budgets and drift on the live demo | M | E9-T2, E7-T3, E7-T4, E8-T2, E8-T3, E8-T4, E8-T5, E8-T6, E8-T7, E8-T23 |  |
| E9-T4 | Run the full evaluation and the release gate on the live demo | M | E9-T2, E4-T9, E5-T3, E5-T5, E5-T7, E5-T10, E5-T12, E5-T13, E7-T19, E8-T4 |  |
| E9-T5 | Run the demo drills: rollback, reindex, erasure, TTL reaper | M | E9-T4, E7-T20, E7-T21, E7-T22, E7-T23, E7-T24, E7-T25 |  |
| E9-T6 | Record the end-to-end demo: login, cited answer, refusal, trace, deploy, rollback | S | E9-T3, E9-T4, E9-T5 |  |
| E9-T7 | Production, paid: first deploy from the runbook | M | E9-T4, E4-T11, E8-T14, E8-T17, E8-T18, E8-T19, E8-T20, E8-T22, E8-T23 |  |
| E9-T8 | Production, paid: domain cutover and edge tests | S | E9-T7, E8-T21 |  |
| E9-T9 | Production, paid: restore drill | S | E9-T7, E8-T22 |  |
| E9-T10 | Production, paid: load test | M | E9-T8, E8-T24 |  |
| E9-T11 | Production, paid: rollback drill | M | E9-T7, E9-T10 |  |

**First slice:** the whole of E2, first and complete, runnable in docker compose. Build order in every epic: ticket number order (T1, T2, ...). Spikes have the first numbers of their epic, then the stories. E2-T1 and E2-T3 have no dependency (E2-T4 and E2-T10 need E2-T3). Then the code epics run strictly one at a time: E3, E4, E5, E6, E7, E8. E8 is observability (E8-T1..T7), production code (E8-T8..T24), then Kubernetes (E8-T25), which nothing depends on. Then E9: the demo (E9-T1..T6), then production, paid (E9-T7..T11). No demo ticket depends on E9-T7..T11, so prod work cannot block the demo.

## 4. Dependencies

```mermaid
flowchart LR
  K1["E2-T1 spike S-K1"] --> SP["E2-T2 spikes S-L1, S-E1"] --> KE["E2-T5 Kong /llm/*"] --> GW["E2-T6 gateway v0"] --> LED["E2-T7 cost meter"]
  LED --> EMB["E2-T8 embeddings"] --> RR["E2-T9 rerank"] --> SSE["E2-T11 answer + SSE"]
  GW --> SSE
  VK["E2-T10 Valkey"] --> SSE
  SSE --> LIM["E2-T14 request limits"]
  LED --> HAR["E5-T1/2 replay + env target"]
  RET["E1-T6 hybrid retrieval (done)"] --> HAR
  COV["E2-T3, E2-T4 CI split and coverage gate"] --> UI["E3-T1 frontend scaffold"] --> CT["E3-T2 API contract"] --> PW["E3-T5..T13 login, stream, UI, Playwright"]
  SSE --> CT
  PW --> LOC["E9-T1 full local run"]
  CON["E4-T2..T6 ingest, connectors"] --> GG["E5-T3 golden-gen"]
  HAR --> GG --> SV["E5-T5 human span-verify"] --> JO["E5-T6 judge run"] --> JL["E5-T7 human labels"] --> CAL["E5-T9 calibration"] --> LAD["E5-T10 ladder"] --> REL["E7-T19 release gate"]
  INF["E7-T3, E7-T6, E7-T7, E7-T9..T15, E7-T17 stacks + env-up/down"] --> SK["E9-T2 AWS bring-up and smoke"]
  SSE --> LOC --> SK --> EV["E9-T4 live evaluation and gate"] --> DR["E9-T5 drills"] --> REC["E9-T6 recording"]
  SK --> OB["E9-T3 live observability"] --> REC
  INF --> REL --> EV
  EV --> PRD["E9-T7..T11 production, paid"]
```

The graph shows ticket dependencies. Work order is still one epic at a time.

## 5. Critical path (computed from `depends_on`, S = 0.5 d, M = 1 d)

| Plan | Total | Remaining (done = 0) | Chain |
|---|---|---|---|
| v2 (315 tickets) | 27.0 days, 31 tickets | 23.0 days | E0-T3 .. E0-T14 -> v2-E1 -> v2-E3 -> v2-E4 -> v2-E13-T7 -> v2-E8-T4 .. v2-E8-T16 (`plan-git-check.md` Part C) |
| v3.4 | 34.5 days, 38 tickets on the chain | 34.0 days (37 open tickets) | E2-T1 -> E2-T2 -> E2-T5 -> E2-T6 -> E2-T7 -> E2-T8 -> E2-T9 -> E2-T11 -> E2-T13 -> E4-T2 -> E4-T3 -> E4-T8 -> E4-T9 -> E7-T6 -> E7-T7 -> E7-T9 -> E7-T11 -> E7-T12 -> E7-T13 -> E7-T14 -> E7-T15 -> E7-T17 -> E8-T10 -> E8-T14 -> E8-T15 -> E8-T16 -> E8-T18 -> E8-T20 -> E8-T21 -> E8-T24 -> E9-T1 -> E9-T2 -> E9-T4 -> E9-T7 -> E9-T8 -> E9-T10 -> E9-T11 (full total chain: E0-T3 -> E0-T4 -> E0-T5 -> E0-T11 -> E0-T12 -> E0-T13 -> E0-T14 -> E0-T16 -> E1-T2 -> E1-T5 -> E4-T2 -> E4-T3 -> E4-T8 -> E4-T9 -> E7-T6 -> E7-T7 -> E7-T9 -> E7-T11 -> E7-T12 -> E7-T13 -> E7-T14 -> E7-T15 -> E7-T17 -> E8-T10 -> E8-T14 -> E8-T15 -> E8-T16 -> E8-T18 -> E8-T20 -> E8-T21 -> E8-T24 -> E9-T1 -> E9-T2 -> E9-T4 -> E9-T7 -> E9-T8 -> E9-T10 -> E9-T11) |

Recomputed by script from the ticket frontmatter on 2026-12-27, with the same weights as v2. The chain goes through the human labelling tickets (E5-T5..T7, ~10-11 h, the longest serial item; if labelling is late, the ladder's retrieval metrics, with no judge, still run, 13.9), the E7 release and deploy tickets, the E8 production code and ends in paid production (E9-T10, E9-T11); the demo (E9-T1 to T6) does not wait for that end.

## 6. Decisions taken by the planner (2026-12-14, no asks)

| # | Item | Decision | Evidence |
|---|---|---|---|
| P1 | JWT library | PyJWT >= 2.15.1 with `PyJWKClient` (JWKS cache 300 s), `algorithms=["RS256"]`, check iss, token_use and client_id/aud in code; stay on the latest release (2026 CVEs were in PyJWKClient). joserfc and python-jose rejected (CVEs; python-jose unmaintained since 2025-05). `aws-jwt-verify` is JS only | `memory/workflows/wf-20261213-1421-3a8e/plan-pins.md` |
| P2 | Kong | `kong:3.9.5` exists (2026-12-02, amd64 + arm64), latest 3.9.x. E2-T5 creates `kong/` (image pinned by digest, model egress `/llm/*`); E7-T8 turns it into the `fa-kong` service image (ECS wiring is E7-T11) | plan-pins.md, decision-v3.1 D33 |
| P3 | RDS PG / pgvector | Pin RDS PostgreSQL 17.12 (pgvector 0.8.6); the design floor stays pgvector >= 0.8.1 (exact 0.8.1 only on 17.8/17.9). us-east-1 availability confirmed by E7-T6 at apply | plan-pins.md |
| P4 | Library pins | langfuse 5.3.0, FastAPI 0.168.1 (0.162 is not current; E2-T11 confirms `fastapi.sse` in the pinned release, else sse-starlette 3.6), Terraform >= 1.11 (1.17.3 current), AWS provider 6.75.x. The `anthropic` pin is removed (E2-T6 removes the package); the OpenAI-compatible client is the existing `httpx`, no `openai` SDK (E2-T6). Implementing tickets pin in lockfiles and update 11-tech-stack | plan-pins.md, E2-T6 |
| P5 | Kept-done tickets | All 24 confirmed on origin/main (merged PR + closed issue). They stay `done`; spikes with demo or UNVERIFIED results (v2-E2-T3, v2-E2-T10, v2-E11-T1, v2-E12-T1, v2-E12-T2, v2-E12-T3) are history or inputs only | plan-git-check.md Part A |
| P6 | E0-T13 | Finishes as scoped; v3 CI deltas are E7-T5 | draft section 1 |
| P7 | E7-T18 | Its block was an arch gap (knob `LOG_MAX_FIELD_CHARS` had no config row). The row is added to 09 9.2.1; the failed test run was a missing venv, a builder matter | plan-git-check.md Part B |
| P8 | Epic keys | v3 lanes get new keys E7-E3; E0 stays. Kept tickets E7-T8, E7-T18, E3-T1 move into their lane folders with key unchanged | layout: keys never change |
| P9 | Old folders | v2-E1-E13 move to `epic/_v2/` with `git mv` (history kept, files unchanged); every old ticket is mapped in [v2-ticket-map.md](v2-ticket-map.md) | ADR-053 |
| P10 | Slice files | The per-lane ticket tables above are the slices (no separate slice-<epic>.md); writers read them plus the named arch sections | token budget |
| P11 | Golden-gen timing | Connectors and golden-gen run locally against frozen interfaces, not after the skeleton smoke; keeps the critical path at the labelling chain | draft section 3 |
| P12 | Code first, demo last | E0 to E8 are code with unit and integration tests; E9 runs it end to end; the paid production runs come last and the demo does not wait for them (2026-12-27) | decision-v3.4 |
| P13 | Frontend and backend | Two separate systems in one repo, joined only by the HTTP contract (ADR-078) | decision-v3.4 addendum |
| P14 | Workflows | One workflow for one job, gate jobs as required checks, delete branch on merge (ADR-079) | decision-v3.4 addendum 2 |

## 7. Conditional work

| Item | Condition | If it fails |
|---|---|---|
| CloudFront edge (E7-T12) | S-A1 passes | ALB HTTPS with imported self-signed cert; SPA served by the api |
| Rerank failures <= 0.3% (E2-T2, E5-T10) | measured over at least 1,000 calls | a second equal call at 700 ms; if that also fails, tell Keshav the full-answer rate; the gate stays on |
| 15 rerank candidates (E5-T10) | within 2 points of 30 | 30 candidates cut to 300 tokens each |
| Kong passes `x-ratelimit-*` and cache fields (E2-T1) | spike | shed ladder driven by 429 and `retry-after` only |
| Lambda TTL layer 2 (E7-T20) | E7-T2 passes | layer-1 GitHub cron only, plus 2 Budgets |
| Model egress on Kong OSS (E2-T5) | S-K1, model part (E2-T1) | embeddings: plain Kong service with `request-transformer` that adds the key; other parts: recorded in the ADR-054 addendum, TBD where arch says TBD |
| Answer model latency and strict JSON schema (E2-T6) | S-L1 (E2-T2) | TTFT or rate: shorter quotes, new target by Keshav; schema: TBD |
| Query embed latency (E2-T8) | S-E1 (E2-T2) | full-text only |
| Luna rerank time (E2-T9): p95 target 700 ms, hard timeout 1,500 ms | S-E1 (E2-T2) | no score = passages only (ADR-061) |
| X-Ray export (E8-T2) | S-O1 | CloudWatch logs and metrics only |
| Athena + dbt-athena gold (E4-T9) | S-D1 | fallback recorded in an ADR addendum |
| Cognito claim, same email (E1-T4, E3-T5) | S-C2 | one firm per email |
| Langfuse erasure | OPEN in decision-v3 | excluded from the erasure promise (08 8.9) |

Main risks of v3.2 (nothing below is measured):

| Risk | Checked by |
|---|---|
| terra tokens/s, CPU per turn and search time are unknown; task counts can be wrong by 2x | E2-T2, E9-T10 |
| 15 candidates and `SIMILARITY_FLOOR` need the golden set; until then a turn with no rerank score gets passages only | E5-T10 |
| The full-answer target depends on the luna failure rate | E2-T2, E5-T10 |
| SSE through CloudFront and header pass-through in Kong are not documented | E7-T1, E2-T1 |
| The first full run on AWS is late, so an AWS problem shows late; the spikes, the plan tests and E9-T2 as the first AWS ticket lower this risk, they do not remove it | E9-T2 |

## 8. Not planned in v3.2

Kafka runtime, cells runtime, tenant move, multi-login, Kong Enterprise and AI-licence plugins (`ai-proxy-advanced`, `ai-rate-limiting-advanced`), `ai-prompt-guard`, OpenAI Batch and Files endpoints, S3 upload connector, Model Armor, Secrets Manager, NAT, Aurora, Redshift, Dagster, RDS Proxy, LIST partitions, semantic cache, signed deletion receipts and canary drill, reconciliation job, quarantine UI, private publisher items, any real client data. Risks and triggers for prod are in 07 7.0 (second model provider, read replica, token bucket in Valkey, table partitions).

Removed in v3.1: Anthropic and Voyage as providers, and the Bedrock stub and route (ADR-054..057). The cross-vendor judge stays an open question, not a task. Ticket #377 (local Ollama route) removed 2026-12-25 (D40).
