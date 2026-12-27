# Ticket map, final (2026-12-27)

## 1. Tickets with an issue
| Key on GitHub (commit 7449ce2) | Final key | Issue | Final title |
|---|---|---|---|
| E0-T1 | E0-T1 | #2 | Spike: confirm Langfuse Cloud accepts SDK 5.x with masking |
| E0-T2 | E0-T2 | #3 | Build the backend image from poetry.lock with dev and runtime stages |
| E0-T3 | E0-T3 | #4 | One typed config that fails boot on missing secrets |
| E0-T4 | E0-T4 | #5 | Add a retired-model check for configured model ids |
| E0-T5 | E0-T5 | #6 | Add /healthz and /readyz with database and model checks |
| E0-T6 | E0-T6 | #7 | Remove LiteLLM and Kong wiring; call Anthropic directly |
| E0-T7 | E0-T7 | #8 | Remove LiteLLM and Kong resources from Terraform |
| E0-T8 | E0-T8 | #9 | Replace Langfuse v2 tracing with an SDK 5.x wrapper |
| E0-T9 | E0-T9 | #10 | Alembic baseline from schema.sql and the migrate entrypoint |
| E0-T10 | E0-T10 | #11 | Add vitest and a frontend dev image |
| E0-T11 | E0-T11 | #12 | Rewrite docker compose with healthchecks and env-driven host ports |
| E0-T12 | E0-T12 | #13 | Split unit and integration tests and add a dependency start script |
| E0-T13 | E0-T13 | #14 | Rewrite CI: lockfile installs, service containers, all checks |
| E0-T14 | E0-T14 | #15 | Add trivy, gitleaks and pip-audit jobs that fail the PR |
| E0-T15 | E0-T15 | #118 | Add test helpers: VCR replay, race harness, Kafka-off |
| E0-T16 | E0-T16 | #458 | Remove v2 application code from master; keep the E0 foundation |
| E1-T1 | E1-T1 | #379 | Spike S-V1: measure Voyage embed latency, dim and free tier |
| E1-T2 | E1-T2 | #381 | Add v3 Alembic migrations: tenants, bitemporal chunks, indexes |
| E1-T3 | E1-T3 | #384 | Create four DB roles, FORCE RLS on every table, leak matrix |
| E1-T4 | E1-T4 | #385 | Verify Cognito JWTs with PyJWT and set the tenant session |
| E1-T5 | E1-T5 | #387 | Add Voyage voyage-4 embed client with sha256 embedding cache |
| E1-T6 | E1-T6 | #389 | Build hybrid dense+FTS RRF retrieval and freeze the Retriever schema |
| E1-T7 | E1-T7 | #391 | Add rerank-3-lite top-6 with 700 ms timeout and RRF fallback |
| E1-T8 | E1-T8 | #409 | Add confidence gate with thresholds fitted on the golden set |
| E1-T9 | E1-T9 | #392 | Add Postgres answer cache with exact sha256 key and 24 h TTL |
| E1-T10 | E1-T10 | #388 | Add embedding generations with active-pointer switch and rollback |
| E1-T11 | E1-T11 | #386 | Add cell-ready id keys and 421 on wrong cell |
| E1-T12 | E1-T12 | #380 | Spike S-C2: Cognito same email in two tenants, custom claim |
| E2-T1 | E2-T1 | #473 | Spike S-K1: Kong 3.9.5 model egress without a licence |
| E2-T2 | E2-T2 | #474 | Add Kong model egress routes /llm/* to the compose stack |
| E2-T3 | E2-T3 | #374 | Spikes S-L1 and S-E1: answer, embed and rerank through Kong |
| E2-T4 | E2-T4 | #375 | llm_gateway v0: frozen types and OpenAI adapter through Kong |
| E2-T5 | E2-T5 | #382 | Cost meter, llm_ledger appends and OpenAI replay cassettes |
| E2-T6 | E2-T6 | #475 | Replace Voyage embeddings with OpenAI embeddings through Kong |
| E2-T7 | E2-T7 | #476 | Replace Voyage rerank with luna scoring through Kong |
| E2-T9 | E2-T9 | #390 | Build the answer workflow and SSE mapper with the eight events |
| E2-T10 | E2-T10 | #376 | Circuit breaker, terra to luna to retrieval-only, concurrency slot |
| E2-T11 | E2-T11 | #383 | Per-tenant monthly budgets and ledger export |
| E2-T13 | E2-T13 | #378 | Add the langfuse-tracer Kong plugin for one generation per model call |
| E3-T1 | E3-T1 | #190 | Scaffold Vite + React 19 + TS frontend |
| E3-T2 | E3-T2 | #433 | Cognito managed login with PKCE, tokens in memory |
| E3-T3 | E3-T3 | #434 | fetch-based SSE client with sentence-gated rendering |
| E3-T4 | E3-T4 | #435 | Cited answer UI: sanitized markdown, citation panels |
| E3-T5 | E3-T5 | #437 | Degraded and refusal UI, disclaimer and licence footers |
| E3-T6 | E3-T6 | #438 | Playwright specs: login, streamed cited answer, refusal, 401 |
| E4-T1 | E4-T1 | #393 | Spike S-D1: Athena + dbt-athena and plain-Parquet erasure probe |
| E4-T2 | E4-T2 | #395 | S2 eCFR Part 275 committed-file connector and ingest run-task |
| E4-T3 | E4-T3 | #396 | Connector protocol, HTTP fetch base, bronze sha256 and silver layers |
| E4-T4 | E4-T4 | #397 | S3 EUR-Lex connector |
| E4-T5 | E4-T5 | #398 | S4 legislation.gov.uk connector |
| E4-T6 | E4-T6 | #399 | S1 SEC 497K fund prospectus connector, 50-fund sample |
| E4-T7 | E4-T7 | #400 | Worker outbox relay (SKIP LOCKED) and the D28 contract |
| E4-T8 | E4-T8 | #401 | Quarantine table and Pandera silver validation |
| E4-T9 | E4-T9 | #402 | Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage |
| E4-T10 | E4-T10 | #394 | Three synthetic firms overlay: tier, jurisdiction, honeytokens |
| E5-T1 | E5-T1 | #405 | Build replay smoke harness: local target, 40 items, 0 live calls |
| E5-T2 | E5-T2 | #407 | Add env target and freeze the eval report schema |
| E5-T3 | E5-T3 | #408 | Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong |
| E5-T4 | E5-T4 | #410 | Build labelling CLI: span-verify and judge-label modes |
| E5-T5 | E5-T5 | #411 | HUMAN: span-verify 150 core golden items (~6 h) |
| E5-T6 | E5-T6 | #412 | Run the judge over 150 system outputs with gpt-6.2-sol |
| E5-T7 | E5-T7 | #413 | HUMAN: label 150 judge outputs (~3-4 h) |
| E5-T8 | E5-T8 | #414 | Build stats module: paired, cluster-aware, Holm m=3 |
| E5-T9 | E5-T9 | #415 | Calibrate judge: TPR and TNR >= 0.8 on 150 labels |
| E5-T10 | E5-T10 | #416 | Run the retrieval ladder A0-A3 with paired stats |
| E5-T11 | E5-T12 | #418 | Add online sampling and judge scoring on messages |
| E5-T12 | E5-T13 | #406 | Make prompts Git-canonical with best-effort Langfuse mirror |
| E6-T1 | E6-T1 | #419 | Citation verifier bound to source labels and quotes |
| E6-T2 | E6-T2 | #420 | Input guard: Presidio, injection heuristics, spotlighting, disclaimer |
| E6-T3 | E6-T3 | #421 | Numeric gate: every number must appear in cited text |
| E6-T4 | E6-T4 | #422 | Sentence-buffered PII-out scan |
| E6-T5 | E6-T5 | #423 | Ingest scan into quarantine |
| E6-T6 | E6-T6 | #424 | Injection ASR and PII eval sets with per-guard report |
| E6-T7 | E6-T7 | #425 | Refusal policy, role policy, licence footers, OWASP map test |
| E7-T1 | E7-T1 | #362 | Spike S-A1: CloudFront free plan, SSE and 30 s read timeout |
| E7-T3 | E7-T2 | #365 | Spike: Lambda and EventBridge inside the AWS free plan |
| E7-T4 | E7-T3 | #366 | Terraform bootstrap stack: state, ECR, OIDC roles, budgets |
| E7-T6 | E7-T5 | #363 | PR CI v3 deltas: PG17 service, IaC checks, no Kafka |
| E7-T5 | E7-T6 | #367 | Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM |
| E7-T7 | E7-T8 | #43 | Make fa-kong a service image: status 8100 and graceful stop |
| E7-T8 | E7-T11 | #368 | Add both ALBs to core and the app stack with api and kong services |
| E7-T9 | E7-T12 | #369 | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client |
| E7-T10 | E7-T13 | #370 | env-up workflows 1a-1g: preflight to frontend and smoke hook |
| E7-T11 | E7-T16 | #372 | env-down and sweep: destroy in order, prove zero leftovers |
| E7-T12 | E7-T17 | #207 | Structured JSON logging with redaction processor |
| E7-T13 | E7-T18 | #436 | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) |
| E7-T14 | E7-T19 | #417 | Add release gate, eval-run workflow and deterministic CI gate |
| E7-T15 | E7-T20 | #373 | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed |
| E7-T16 | E7-T21 | #371 | Add _deploy and deploy-demo with per-object rollback |
| E7-T17 | E7-T23 | #403 | Erasure ledger, erase_subject, proof and drill |
| E7-T18 | E7-T24 | #404 | reindex-drill and erasure-drill workflows |
| E8-T1 | E8-T1 | #426 | Spike S-O1: OTLP with SigV4 to X-Ray from Python |
| E8-T2 | E8-T2 | #427 | OTel tracing to X-Ray with ADOT then logs-only fallback |
| E8-T3 | E8-T3 | #428 | EMF metrics (15 names, 10 in demo) and one dashboard |
| E8-T4 | E8-T4 | #429 | Four CloudWatch alarms and SLO checks to the SNS topic |
| E8-T5 | E8-T5 | #430 | Langfuse unit counter and sampler for the Hobby budget |
| E8-T6 | E8-T6 | #431 | Spend ledger export and preflight check at env-down |
| E8-T7 | E8-T7 | #432 | readyz v3 checks: RLS, pgvector, keys, verifier, JWKS |

## 2. Tickets with no issue
| Final key | Title | Size |
|---|---|---|
| E2-T8 | Add Valkey to compose and CI, and move the answer cache to it | M |
| E2-T12 | Limit requests per user and tenant in the api | S |
| E2-T14 | Add the api edge middleware: header strip, body limit, fuse, request id | M |
| E4-T11 | Delete old messages and published outbox rows in batches | S |
| E5-T11 | Add the per-tenant exact-scan check, the C3 run and the C5 arm | M |
| E7-T4 | Add terraform/github and the scheduled drift workflow | M |
| E7-T7 | Terraform core: IAM roles, security groups and log groups | M |
| E7-T9 | Terraform jobs: task definitions for run-task jobs | M |
| E7-T10 | Terraform core: both ALBs, listeners and rules | M |
| E7-T14 | Add the Cognito demo users and the release manifest | M |
| E7-T15 | Add jobs schema-check with a committed schema fingerprint | M |
| E7-T22 | Add the smoke check step and the live rollback drill | M |
| E8-T8 | Replay erasures from S3 after a database restore | S |
| E8-T9 | Create the prod AWS account stack and block destroy tools | M |
| E8-T10 | Add the prod destroy guard and drift check | M |
| E8-T11 | Terraform dns-prod: zone and certificates | S |
| E8-T12 | Terraform prod core: network, RDS Multi-AZ, Valkey, secrets and roles | M |
| E8-T13 | Terraform prod core: secrets, roles, jobs and the schema-check schedule | M |
| E8-T14 | Add the infra-prod workflow with approval | M |
| E8-T15 | Terraform prod app: three services in 2 zones with autoscaling | M |
| E8-T16 | Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling | M |
| E8-T17 | Promote images to prod: copy by digest, compare, sign, verify | M |
| E8-T18 | Add deploy-prod: approval, gate check, alarm rollback, smoke | M |
| E8-T19 | Add the weekly-digest job: rescan images, check that digests exist | S |
| E8-T20 | Add ops-prod: first prod tenants, users and corpus | M |
| E8-T21 | Run the first prod deploy from a runbook | M |
| E8-T22 | Prod cutover: app domain and Cognito callback, test the edge | S |
| E8-T23 | Add the prod restore action and drill: restore, replay, switch | M |
| E8-T24 | Sync Langfuse datasets, score configs and model prices from git | S |
| E8-T25 | Load test prod and run the rollback drill (launch gate) | M |
| E8-T26 | Run the rollback drill (launch gate) | M |
| E8-T27 | Add the kustomize base and the kind CI job | M |

## 3. Removed
| Old key | Issue | New issue title |
|---|---|---|
| E7-T2 | #364 | `[Removed] Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins` |

## 4. Splits
| Before the split | Result | Parts | Main (keeps file and issue) | New part |
|---|---|---|---|---|
| E5-T10 | made | E5-T10 + E5-T11 | E5-T10 | E5-T11 |
| E7-T6 | made | E7-T6 + E7-T7 | E7-T6 | E7-T7 |
| E7-T9 | made | E7-T10 + E7-T11 | E7-T11 | E7-T10 |
| E7-T11 | made | E7-T13 + E7-T14 | E7-T13 | E7-T14 |
| E7-T18 | made | E7-T21 + E7-T22 | E7-T21 | E7-T22 |
| E8-T9 | made | E8-T9 + E8-T10 | E8-T9 | E8-T10 |
| E8-T11 | made | E8-T12 + E8-T13 | E8-T12 | E8-T13 |
| E8-T18 | made | E8-T20 + E8-T21 | E8-T20 | E8-T21 |
| E8-T22 | made | E8-T25 + E8-T26 | E8-T25 | E8-T26 |
