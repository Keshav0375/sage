# Publish diff: v3.3 against 3e3459d

| Key | Issue | Old title | New title | Body changed | File |
|---|---|---|---|---|---|
| E0 | 1 | Foundation | Foundation | no | context/finadvisor/epic/E0-foundation/epic.md |
| E0-T7 | 8 | Remove LiteLLM and Kong resources from Terraform | Remove LiteLLM and Kong resources from Terraform | yes | context/finadvisor/epic/E0-foundation/tickets/E0-T7-remove-litellm-and-kong-resources-from-terraform.md |
| E1 | 356 | RAG core: schema, RLS, identity, retrieval, gate, cache | RAG core: schema, RLS, identity, retrieval, gate, cache | yes | context/finadvisor/epic/E1-rag-core/epic.md |
| E1-T10 | 388 | Add embedding generations with active-pointer switch and rollback | Add embedding generations with active-pointer switch and rollback | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T10-embedding-generations-active-pointer-switch.md |
| E1-T12 | 380 | Spike S-C2: Cognito same email in two tenants, custom claim | Spike S-C2: Cognito same email in two tenants, custom claim | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T12-spike-s-c2-cognito-same-email-claim.md |
| E1-T2 | 381 | Add v3 Alembic migrations: tenants, bitemporal chunks, indexes | Add v3 Alembic migrations: tenants, bitemporal chunks, indexes | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T2-v3-migrations-tenancy-bitemporal-vector-fts.md |
| E1-T3 | 384 | Create four DB roles, FORCE RLS on every table, leak matrix | Create four DB roles, FORCE RLS on every table, leak matrix | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T3-four-roles-force-rls-and-leak-matrix.md |
| E1-T4 | 385 | Verify Cognito JWTs with PyJWT and set the tenant session | Verify Cognito JWTs with PyJWT and set the tenant session | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T4-cognito-jwt-verify-and-principal-session.md |
| E1-T5 | 387 | Add Voyage voyage-4 embed client with sha256 embedding cache | Add Voyage voyage-4 embed client with sha256 embedding cache | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T5-voyage-embed-client-with-sha256-cache.md |
| E1-T6 | 389 | Build hybrid dense+FTS RRF retrieval and freeze the Retriever schema | Build hybrid dense+FTS RRF retrieval and freeze the Retriever schema | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T6-hybrid-retrieval-sql-and-retriever-schema.md |
| E1-T7 | 391 | Add rerank-3-lite top-6 with 700 ms timeout and RRF fallback | Add rerank-3-lite top-6 with 700 ms timeout and RRF fallback | no | context/finadvisor/epic/E1-rag-core/tickets/E1-T7-rerank-3-lite-top6-with-fallback.md |
| E1-T8 | 409 | Add confidence gate with thresholds fitted on the golden set | Add confidence gate with thresholds fitted on the golden set | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T8-confidence-gate-fitted-on-golden-set.md |
| E1-T9 | 392 | Add Postgres answer cache with exact sha256 key and 24 h TTL | Add Postgres answer cache with exact sha256 key and 24 h TTL | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T9-postgres-answer-cache-exact-sha256-ttl.md |
| E2 | 355 | LLM gateway and answer workflow | LLM gateway and answer workflow | yes | context/finadvisor/epic/E2-llm-gateway/epic.md |
| E2-T1 | 473 | Spike S-K1: Kong 3.9.5 model egress without a licence | Spike S-K1: Kong 3.9.5 model egress without a licence | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T1-spike-s-k1-kong-model-egress.md |
| E2-T10 | 376 | Circuit breaker, terra to luna to retrieval-only, concurrency slot | Circuit breaker, terra to luna to retrieval-only, concurrency slot | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T10-breaker-tier-degrade-concurrency.md |
| E2-T11 | 383 | Stop paid model calls at $25 a month and export the ledger | Per-tenant monthly budgets and ledger export | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T11-budget-guard-ledger-export.md |
| E2-T12 | 482 | - | Limit requests per user and tenant in the api | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T12-api-request-limits.md |
| E2-T13 | 378 | Add the langfuse-tracer Kong plugin for one generation per model call | Add the langfuse-tracer Kong plugin for one generation per model call | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T13-langfuse-generation-spans.md |
| E2-T14 | 483 | - | Add the api edge middleware: header strip, body limit, fuse, request id | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T14-api-edge-middleware.md |
| E2-T2 | 474 | Add Kong model egress routes /llm/* to the compose stack | Add Kong model egress routes /llm/* to the compose stack | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T2-kong-model-egress-service.md |
| E2-T3 | 374 | Spikes S-L1 and S-E1: answer, embed and rerank through Kong | Spikes S-L1 and S-E1: answer, embed and rerank through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T3-spike-s-c1-citations-ttft-rate-tier.md |
| E2-T4 | 375 | llm_gateway v0: frozen types and OpenAI adapter through Kong | llm_gateway v0: frozen types and OpenAI adapter through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T4-llm-gateway-v0-interface-freeze.md |
| E2-T5 | 382 | Cost meter, llm_ledger appends and OpenAI replay cassettes | Cost meter, llm_ledger appends and OpenAI replay cassettes | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T5-cost-meter-ledger-cassettes.md |
| E2-T6 | 475 | Replace Voyage embeddings with OpenAI embeddings through Kong | Replace Voyage embeddings with OpenAI embeddings through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T6-openai-embeddings-through-kong.md |
| E2-T7 | 476 | Replace Voyage rerank with luna scoring through Kong | Replace Voyage rerank with luna scoring through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T7-luna-rerank-through-kong.md |
| E2-T8 | 481 | - | Add Valkey to compose and CI, and move the answer cache to it | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md |
| E2-T9 | 390 | Build the answer workflow and SSE mapper with the eight events | Build the answer workflow and SSE mapper with the eight events | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T9-answer-workflow-sse-mapper.md |
| E3 | 361 | SPA: login, streamed cited answer, Playwright | SPA: login, streamed cited answer, Playwright | yes | context/finadvisor/epic/E3-spa/epic.md |
| E3-T1 | 190 | Scaffold Vite + React 19 + TS frontend | Scaffold Vite + React 19 + TS frontend | yes | context/finadvisor/epic/E3-spa/tickets/E3-T1-replace-next-js-14-with-a-vite-react-19-ts-scaff.md |
| E3-T2 | 433 | Cognito managed login with PKCE, tokens in memory | Cognito managed login with PKCE, tokens in memory | yes | context/finadvisor/epic/E3-spa/tickets/E3-T2-cognito-managed-login-pkce-memory-tokens.md |
| E3-T3 | 434 | fetch-based SSE client with sentence-gated rendering | fetch-based SSE client with sentence-gated rendering | yes | context/finadvisor/epic/E3-spa/tickets/E3-T3-fetch-sse-client-sentence-gated-rendering.md |
| E3-T4 | 435 | Cited answer UI: sanitized markdown, citation panels | Cited answer UI: sanitized markdown, citation panels | yes | context/finadvisor/epic/E3-spa/tickets/E3-T4-cited-answer-ui-sanitized-markdown.md |
| E3-T5 | 437 | Degraded and refusal UI, disclaimer and licence footers | Degraded and refusal UI, disclaimer and licence footers | yes | context/finadvisor/epic/E3-spa/tickets/E3-T5-degraded-refusal-ui-footers.md |
| E3-T6 | 438 | Playwright specs: login, streamed cited answer, refusal, 401 | Playwright specs: login, streamed cited answer, refusal, 401 | yes | context/finadvisor/epic/E3-spa/tickets/E3-T6-playwright-specs-login-answer-refusal-401.md |
| E4 | 357 | Data platform | Data platform | yes | context/finadvisor/epic/E4-data-platform/epic.md |
| E4-T10 | 394 | Three synthetic firms overlay: tier, jurisdiction, honeytokens | Three synthetic firms overlay: tier, jurisdiction, honeytokens | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T10-synthetic-firms-overlay.md |
| E4-T11 | 484 | - | Delete old messages and published outbox rows in batches | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T11-retention-batch-delete.md |
| E4-T2 | 395 | S2 eCFR Part 275 committed-file connector and ingest run-task | S2 eCFR Part 275 committed-file connector and ingest run-task | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T2-s2-ecfr-connector-ingest-run-task.md |
| E4-T3 | 396 | Connector protocol, HTTP fetch base, bronze sha256 and silver layers | Connector protocol, HTTP fetch base, bronze sha256 and silver layers | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T3-connector-protocol-http-base-bronze-silver.md |
| E4-T4 | 397 | S3 EUR-Lex connector | S3 EUR-Lex connector | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T4-s3-eurlex-connector.md |
| E4-T5 | 398 | S4 legislation.gov.uk connector | S4 legislation.gov.uk connector | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T5-s4-legislation-gov-uk-connector.md |
| E4-T6 | 399 | S1 SEC 497K fund prospectus connector, 50-fund sample | S1 SEC 497K fund prospectus connector, 50-fund sample | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T6-s1-sec-497k-connector.md |
| E4-T7 | 400 | Worker outbox relay (SKIP LOCKED) and the D28 contract | Worker outbox relay (SKIP LOCKED) and the D28 contract | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T7-worker-outbox-relay-d28-contract.md |
| E4-T8 | 401 | Quarantine table and Pandera silver validation | Quarantine table and Pandera silver validation | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T8-quarantine-pandera-silver-validation.md |
| E4-T9 | 402 | Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage | Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T9-athena-glue-dbt-gold-models.md |
| E5 | 358 | Evaluation and LLMOps (L-EVAL) | Evaluation and LLMOps (L-EVAL) | yes | context/finadvisor/epic/E5-evaluation-llmops/epic.md |
| E5-T1 | 405 | Build replay smoke harness: local target, 10 items, 0 live calls | Build replay smoke harness: local target, 40 items, 0 live calls | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T1-replay-smoke-harness-local-target.md |
| E5-T10 | 416 | Run the retrieval ladder A0-A3 with paired stats | Run the retrieval ladder A0-A3 with paired stats | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T10-ladder-run-a0-a3.md |
| E5-T11 | 485 | - | Add the per-tenant exact-scan check, the C3 run and the C5 arm | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T11-per-tenant-exact-scan-and-c5-arm.md |
| E5-T12 | 418 | Add online sampling and judge scoring on messages | Add online sampling and judge scoring on messages | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T12-online-sampling-and-judge-on-messages.md |
| E5-T13 | 406 | Make prompts Git-canonical with best-effort Langfuse mirror | Make prompts Git-canonical with best-effort Langfuse mirror | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T13-prompts-git-canonical-langfuse-mirror.md |
| E5-T2 | 407 | Add env target and freeze the eval report schema | Add env target and freeze the eval report schema | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T2-env-target-and-eval-report-schema.md |
| E5-T3 | 408 | Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong | Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T3-golden-schema-validator-and-golden-gen.md |
| E5-T5 | 411 | HUMAN: span-verify 150 core golden items (~6 h) | HUMAN: span-verify 150 core golden items (~6 h) | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T5-human-span-verify-150-core-items.md |
| E5-T7 | 413 | HUMAN: label 150 judge outputs (~3-4 h) | HUMAN: label 150 judge outputs (~3-4 h) | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T7-human-judge-labels-150-outputs.md |
| E5-T9 | 415 | Calibrate judge: TPR and TNR >= 0.8 on 150 labels | Calibrate judge: TPR and TNR >= 0.8 on 150 labels | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T9-judge-calibration-tpr-tnr.md |
| E6 | 359 | Safety: verifiers, guards and safety eval sets | Safety: verifiers, guards and safety eval sets | yes | context/finadvisor/epic/E6-safety/epic.md |
| E6-T1 | 419 | Citation verifier bound to source labels and quotes | Citation verifier bound to source labels and quotes | yes | context/finadvisor/epic/E6-safety/tickets/E6-T1-citation-verifier-bound-to-ranges.md |
| E6-T2 | 420 | Input guard: Presidio, injection heuristics, spotlighting, disclaimer | Input guard: Presidio, injection heuristics, spotlighting, disclaimer | yes | context/finadvisor/epic/E6-safety/tickets/E6-T2-input-guard-presidio-injection-spotlight.md |
| E6-T3 | 421 | Numeric gate: every number must appear in cited text | Numeric gate: every number must appear in cited text | yes | context/finadvisor/epic/E6-safety/tickets/E6-T3-numeric-gate.md |
| E6-T4 | 422 | Sentence-buffered PII-out scan | Sentence-buffered PII-out scan | yes | context/finadvisor/epic/E6-safety/tickets/E6-T4-sentence-buffered-pii-out-scan.md |
| E6-T5 | 423 | Ingest scan into quarantine | Ingest scan into quarantine | yes | context/finadvisor/epic/E6-safety/tickets/E6-T5-ingest-scan-into-quarantine.md |
| E6-T6 | 424 | Injection ASR and PII eval sets with per-guard report | Injection ASR and PII eval sets with per-guard report | yes | context/finadvisor/epic/E6-safety/tickets/E6-T6-injection-asr-and-pii-eval-sets.md |
| E6-T7 | 425 | Refusal policy, role policy, licence footers, OWASP map test | Refusal policy, role policy, licence footers, OWASP map test | yes | context/finadvisor/epic/E6-safety/tickets/E6-T7-refusal-role-policy-footers-owasp-map.md |
| E7 | 354 | Infrastructure and delivery | Infrastructure and delivery | yes | context/finadvisor/epic/E7-infra-and-delivery/epic.md |
| E7-T1 | 362 | Spike S-A1: CloudFront free plan, SSE and 30 s read timeout | Spike S-A1: CloudFront free plan, SSE and 30 s read timeout | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T1-spike-s-a1-cloudfront-sse.md |
| E7-T10 | 489 | - | Terraform core: both ALBs, listeners and rules | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T10-terraform-core-albs.md |
| E7-T11 | 368 | Terraform app: one ECS service, kong/api/worker task, ALB | Terraform app: demo api and kong services | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T11-terraform-app-stack.md |
| E7-T12 | 369 | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T12-terraform-edge-stack.md |
| E7-T13 | 370 | env-up workflows 1a-1g: preflight to frontend and smoke hook | env-up workflows: preflight to frontend and smoke hook | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T13-env-up-workflows.md |
| E7-T14 | 490 | - | Add the Cognito demo users and the release manifest | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T14-demo-users-and-release-manifest.md |
| E7-T15 | 491 | - | Add jobs schema-check with a committed schema fingerprint | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T15-jobs-schema-check.md |
| E7-T16 | 372 | env-down and sweep: destroy in order, prove zero leftovers | env-down and sweep: destroy in order, prove zero leftovers | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T16-env-down-and-sweep.md |
| E7-T17 | 207 | Structured JSON logging with redaction processor | Structured JSON logging with redaction processor | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T17-structured-json-logging-with-redaction-processor.md |
| E7-T18 | 436 | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T18-skeleton-smoke-80-smoke.md |
| E7-T19 | 417 | Add release gate, eval-run workflow and deterministic CI gate | Add release gate, eval-run workflow and deterministic CI gate | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T19-release-gate-eval-run-workflow.md |
| E7-T2 | 365 | Spike: Lambda and EventBridge inside the AWS free plan | Spike: Lambda and EventBridge inside the AWS free plan | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T2-spike-lambda-eventbridge-free-plan.md |
| E7-T2 | 364 | Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins | close (file deleted) | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T2-spike-s-k1-kong-sse-plugins.md |
| E7-T20 | 373 | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T20-ttl-reaper.md |
| E7-T21 | 371 | Release and rollback: tagged release, task-definition rollback | Add _deploy and deploy-demo with rollback per object | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T21-release-and-rollback.md |
| E7-T22 | 492 | - | Add the smoke check step and the live rollback drill | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T22-smoke-check-and-rollback-drill.md |
| E7-T23 | 403 | Erasure ledger, erase_subject, proof and drill | Erasure ledger, erase_subject, proof and drill | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T23-erasure-ledger-proof-drill.md |
| E7-T24 | 404 | reindex-drill and erasure-drill workflows | reindex-drill and erasure-drill workflows | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T24-reindex-and-erasure-drill-workflows.md |
| E7-T3 | 366 | Terraform bootstrap stack: state, ECR, OIDC roles, budgets | Terraform bootstrap stack: state, ECR, OIDC roles, budgets | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T3-terraform-bootstrap-stack.md |
| E7-T4 | 486 | - | Add terraform/github and the scheduled drift workflow | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T4-terraform-github-and-drift.md |
| E7-T5 | 363 | PR CI v3 deltas: PG17 service, IaC checks, no Kafka | PR CI v3 deltas: PG17 service, IaC checks, no Kafka | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T5-pr-ci-v3-deltas.md |
| E7-T6 | 367 | Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM | Terraform core: VPC, RDS PG17, buckets, Cognito, SSM, ECS cluster | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T6-terraform-core-stack.md |
| E7-T7 | 487 | - | Terraform core: IAM roles, security groups and log groups | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T7-terraform-core-iam-and-log-groups.md |
| E7-T8 | 43 | Kong edge routes and plugins in the DB-less kong.yml | Make fa-kong a service image: status 8100 and graceful stop | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T8-kong-3-9-5-image-and-db-less-kong-yml.md |
| E7-T9 | 488 | - | Terraform jobs: task definitions for run-task jobs | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T9-terraform-jobs-stack.md |
| E8 | 360 | Observability and spend control | Observability and production | yes | context/finadvisor/epic/E8-observability/epic.md |
| E8-T1 | 426 | Spike S-O1: OTLP with SigV4 to X-Ray from Python | Spike S-O1: OTLP with SigV4 to X-Ray from Python | yes | context/finadvisor/epic/E8-observability/tickets/E8-T1-spike-s-o1-otlp-sigv4-to-xray.md |
| E8-T10 | 495 | - | Add the prod destroy guard and drift check | yes | context/finadvisor/epic/E8-observability/tickets/E8-T10-prod-destroy-guard-and-drift.md |
| E8-T11 | 496 | - | Terraform dns-prod: zone and certificates | yes | context/finadvisor/epic/E8-observability/tickets/E8-T11-terraform-dns-prod.md |
| E8-T12 | 497 | - | Terraform prod core: network, RDS Multi-AZ and Valkey | yes | context/finadvisor/epic/E8-observability/tickets/E8-T12-terraform-prod-data.md |
| E8-T13 | 498 | - | Terraform prod core: secrets, roles, jobs and the schema-check schedule | yes | context/finadvisor/epic/E8-observability/tickets/E8-T13-terraform-prod-secrets-roles-jobs.md |
| E8-T14 | 499 | - | Add the infra-prod workflow with approval | yes | context/finadvisor/epic/E8-observability/tickets/E8-T14-infra-prod-workflow.md |
| E8-T15 | 500 | - | Terraform prod app: three services in 2 zones with autoscaling | yes | context/finadvisor/epic/E8-observability/tickets/E8-T15-terraform-prod-app.md |
| E8-T16 | 501 | - | Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling | yes | context/finadvisor/epic/E8-observability/tickets/E8-T16-prod-alarms-and-langfuse-sampling.md |
| E8-T17 | 502 | - | Promote images to prod: copy by digest, compare, sign, verify | yes | context/finadvisor/epic/E8-observability/tickets/E8-T17-promote-images-to-prod.md |
| E8-T18 | 503 | - | Add deploy-prod: approval, gate check, alarm rollback, smoke | yes | context/finadvisor/epic/E8-observability/tickets/E8-T18-deploy-prod-workflow.md |
| E8-T19 | 504 | - | Add the weekly-digest job: rescan images, check that digests exist | yes | context/finadvisor/epic/E8-observability/tickets/E8-T19-weekly-digest-job.md |
| E8-T2 | 427 | OTel tracing to X-Ray with ADOT then logs-only fallback | OTel tracing to X-Ray with ADOT then logs-only fallback | yes | context/finadvisor/epic/E8-observability/tickets/E8-T2-otel-tracing-to-xray.md |
| E8-T20 | 505 | - | Add the ops-prod workflow with tenant, user and ingest jobs | yes | context/finadvisor/epic/E8-observability/tickets/E8-T20-ops-prod-tenants-users-corpus.md |
| E8-T21 | 506 | - | Run the first prod deploy from a runbook | yes | context/finadvisor/epic/E8-observability/tickets/E8-T21-first-prod-deploy.md |
| E8-T22 | 507 | - | Prod cutover: app domain and Cognito callback, test the edge | yes | context/finadvisor/epic/E8-observability/tickets/E8-T22-prod-edge-https.md |
| E8-T23 | 508 | - | Add the prod restore action and drill: restore, replay, switch | yes | context/finadvisor/epic/E8-observability/tickets/E8-T23-restore-drill.md |
| E8-T24 | 509 | - | Sync Langfuse datasets, score configs and model prices from git | yes | context/finadvisor/epic/E8-observability/tickets/E8-T24-langfuse-sync.md |
| E8-T25 | 510 | - | Load test prod with a stub OpenAI (launch gate) | yes | context/finadvisor/epic/E8-observability/tickets/E8-T25-load-test.md |
| E8-T26 | 511 | - | Run the rollback drill (launch gate) | yes | context/finadvisor/epic/E8-observability/tickets/E8-T26-rollback-drill.md |
| E8-T27 | 512 | - | Add the kustomize base and the kind CI job | yes | context/finadvisor/epic/E8-observability/tickets/E8-T27-kustomize-base-and-kind-job.md |
| E8-T3 | 428 | EMF metrics (max 10 names) and one dashboard | EMF metrics (15 names, 10 in demo) and one dashboard | yes | context/finadvisor/epic/E8-observability/tickets/E8-T3-emf-metrics-and-dashboard.md |
| E8-T4 | 429 | Four CloudWatch alarms and SLO checks to the SNS topic | Four CloudWatch alarms and SLO checks to the SNS topic | yes | context/finadvisor/epic/E8-observability/tickets/E8-T4-four-alarms-and-slos.md |
| E8-T5 | 430 | Langfuse unit counter and sampler for the Hobby budget | Langfuse unit counter and sampler for the Hobby budget | yes | context/finadvisor/epic/E8-observability/tickets/E8-T5-langfuse-unit-counter-and-sampler.md |
| E8-T6 | 431 | Spend ledger export and preflight check at env-down | Spend ledger export and preflight check at env-down | yes | context/finadvisor/epic/E8-observability/tickets/E8-T6-spend-ledger-export-at-env-down.md |
| E8-T7 | 432 | readyz v3 checks: RLS, pgvector, keys, verifier, JWKS | readyz v3 checks: RLS, pgvector, keys, verifier, JWKS | yes | context/finadvisor/epic/E8-observability/tickets/E8-T7-readyz-v3-checks.md |
| E8-T8 | 493 | - | Replay erasures from S3 after a database restore | yes | context/finadvisor/epic/E8-observability/tickets/E8-T8-erasure-replay-after-restore.md |
| E8-T9 | 494 | - | Create the prod AWS account stack, roles and image repos | yes | context/finadvisor/epic/E8-observability/tickets/E8-T9-prod-account-stack.md |
| - | - | - | - | yes | context/finadvisor/epic/README.md |
| - | - | - | - | yes | context/finadvisor/epic/plan.md |
| - | - | - | - | yes | context/finadvisor/epic/ticket-renumber.md |
| - | - | - | - | yes | context/finadvisor/epic/v2-ticket-map.md |

## New tickets (no issue yet)

- E2-T12: Limit requests per user and tenant in the api (size S, depends on E2-T9, E2-T8; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T12-api-request-limits.md)
- E2-T14: Add the api edge middleware: header strip, body limit, fuse, request id (size M, depends on E2-T9, E2-T12; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T14-api-edge-middleware.md)
- E2-T8: Add Valkey to compose and CI, and move the answer cache to it (size M, depends on -; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md)
- E4-T11: Delete old messages and published outbox rows in batches (size S, depends on E4-T7; context/finadvisor/epic/E4-data-platform/tickets/E4-T11-retention-batch-delete.md)
- E5-T11: Add the per-tenant exact-scan check, the C3 run and the C5 arm (size M, depends on E5-T10, E1-T7, E1-T8, E4-T10; context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T11-per-tenant-exact-scan-and-c5-arm.md)
- E7-T10: Terraform core: both ALBs, listeners and rules (size S, depends on E7-T7; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T10-terraform-core-albs.md)
- E7-T14: Add the Cognito demo users and the release manifest (size S, depends on E7-T13; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T14-demo-users-and-release-manifest.md)
- E7-T15: Add jobs schema-check with a committed schema fingerprint (size M, depends on E7-T7, E7-T9, E7-T13; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T15-jobs-schema-check.md)
- E7-T22: Add the smoke check step and the live rollback drill (size M, depends on E7-T21; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T22-smoke-check-and-rollback-drill.md)
- E7-T4: Add terraform/github and the scheduled drift workflow (size M, depends on E7-T3; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T4-terraform-github-and-drift.md)
- E7-T7: Terraform core: IAM roles, security groups and log groups (size M, depends on E7-T6; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T7-terraform-core-iam-and-log-groups.md)
- E7-T9: Terraform jobs: task definitions for run-task jobs (size M, depends on E7-T7, E7-T8; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T9-terraform-jobs-stack.md)
- E8-T10: Add the prod destroy guard and drift check (size S, depends on E8-T9, E7-T4, E7-T16; context/finadvisor/epic/E8-observability/tickets/E8-T10-prod-destroy-guard-and-drift.md)
- E8-T11: Terraform dns-prod: zone and certificates (size S, depends on E8-T9; context/finadvisor/epic/E8-observability/tickets/E8-T11-terraform-dns-prod.md)
- E8-T12: Terraform prod core: network, RDS Multi-AZ and Valkey (size M, depends on E7-T6, E7-T10, E8-T9; context/finadvisor/epic/E8-observability/tickets/E8-T12-terraform-prod-data.md)
- E8-T13: Terraform prod core: secrets, roles, jobs and the schema-check schedule (size M, depends on E7-T7, E7-T9, E7-T15, E8-T12, E7-T23, E8-T8, E8-T11; context/finadvisor/epic/E8-observability/tickets/E8-T13-terraform-prod-secrets-roles-jobs.md)
- E8-T14: Add the infra-prod workflow with approval (size M, depends on E7-T12, E8-T10, E8-T11, E8-T13; context/finadvisor/epic/E8-observability/tickets/E8-T14-infra-prod-workflow.md)
- E8-T15: Terraform prod app: three services in 2 zones with autoscaling (size M, depends on E7-T8, E7-T11, E8-T3, E8-T13, E8-T14; context/finadvisor/epic/E8-observability/tickets/E8-T15-terraform-prod-app.md)
- E8-T16: Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling (size M, depends on E8-T3, E8-T4, E8-T5, E8-T12, E8-T15; context/finadvisor/epic/E8-observability/tickets/E8-T16-prod-alarms-and-langfuse-sampling.md)
- E8-T17: Promote images to prod: copy by digest, compare, sign, verify (size M, depends on E7-T19, E7-T21, E8-T9; context/finadvisor/epic/E8-observability/tickets/E8-T17-promote-images-to-prod.md)
- E8-T18: Add deploy-prod: approval, gate check, alarm rollback, smoke (size M, depends on E7-T9, E7-T19, E7-T22, E8-T14, E8-T15, E8-T16, E8-T17; context/finadvisor/epic/E8-observability/tickets/E8-T18-deploy-prod-workflow.md)
- E8-T19: Add the weekly-digest job: rescan images, check that digests exist (size S, depends on E8-T9, E8-T18; context/finadvisor/epic/E8-observability/tickets/E8-T19-weekly-digest-job.md)
- E8-T20: Add the ops-prod workflow with tenant, user and ingest jobs (size M, depends on E7-T9, E7-T24, E8-T18, E4-T2, E4-T10; context/finadvisor/epic/E8-observability/tickets/E8-T20-ops-prod-tenants-users-corpus.md)
- E8-T21: Run the first prod deploy from a runbook (size M, depends on E8-T20; context/finadvisor/epic/E8-observability/tickets/E8-T21-first-prod-deploy.md)
- E8-T22: Prod cutover: app domain and Cognito callback, test the edge (size S, depends on E7-T12, E8-T11, E8-T14, E8-T15, E8-T18, E8-T21; context/finadvisor/epic/E8-observability/tickets/E8-T22-prod-edge-https.md)
- E8-T23: Add the prod restore action and drill: restore, replay, switch (size M, depends on E8-T8, E8-T12, E8-T13, E8-T15, E8-T21; context/finadvisor/epic/E8-observability/tickets/E8-T23-restore-drill.md)
- E8-T24: Sync Langfuse datasets, score configs and model prices from git (size S, depends on E2-T13, E8-T13, E8-T14; context/finadvisor/epic/E8-observability/tickets/E8-T24-langfuse-sync.md)
- E8-T25: Load test prod with a stub OpenAI (launch gate) (size M, depends on E8-T22, E8-T18, E2-T10, E2-T11, E2-T12, E2-T14; context/finadvisor/epic/E8-observability/tickets/E8-T25-load-test.md)
- E8-T26: Run the rollback drill (launch gate) (size S, depends on E8-T25, E8-T21; context/finadvisor/epic/E8-observability/tickets/E8-T26-rollback-drill.md)
- E8-T27: Add the kustomize base and the kind CI job (size M, depends on E2-T2, E2-T8, E2-T14, E4-T7, E7-T8; context/finadvisor/epic/E8-observability/tickets/E8-T27-kustomize-base-and-kind-job.md)
- E8-T8: Replay erasures from S3 after a database restore (size S, depends on E7-T23, E8-T7; context/finadvisor/epic/E8-observability/tickets/E8-T8-erasure-replay-after-restore.md)
- E8-T9: Create the prod AWS account stack, roles and image repos (size M, depends on E7-T3; context/finadvisor/epic/E8-observability/tickets/E8-T9-prod-account-stack.md)

## depends_on changes

- E2-T10: ['E2-T2', 'E2-T4'] -> ['E2-T4', 'E2-T9']
- E2-T11: ['E2-T3', 'E2-T4', 'E2-T11', 'E2-T12'] -> ['E2-T5', 'E2-T9', 'E2-T6', 'E2-T7']
- E2-T13: ['E2-T10', 'E2-T3'] -> ['E2-T2', 'E2-T5']
- E2-T2: ['E2-T9'] -> ['E2-T1']
- E2-T3: ['E2-T10'] -> ['E2-T2']
- E2-T4: ['E2-T1'] -> ['E2-T3']
- E2-T5: ['E2-T2'] -> ['E2-T4']
- E2-T6: ['E2-T3'] -> ['E2-T5']
- E2-T7: ['E2-T11'] -> ['E2-T6']
- E2-T9: ['E2-T2', 'E2-T12'] -> ['E2-T4', 'E2-T7', 'E2-T8']
- E3-T2: ['E3-T6', 'E1-T12'] -> ['E3-T1', 'E1-T12']
- E3-T3: ['E2-T4', 'E3-T6'] -> ['E2-T9', 'E3-T1']
- E3-T4: ['E3-T2'] -> ['E3-T3']
- E3-T5: ['E3-T3', 'E2-T5'] -> ['E3-T4', 'E2-T10']
- E3-T6: ['E3-T4', 'E3-T1'] -> ['E3-T5', 'E3-T2']
- E4-T10: ['E1-T3'] -> ['E1-T3', 'E2-T11', 'E4-T3']
- E4-T2: ['E1-T2', 'E1-T5'] -> ['E1-T2', 'E1-T5', 'E2-T11']
- E4-T7: ['E4-T3'] -> ['E4-T3', 'E2-T9', 'E2-T8']
- E4-T9: ['E4-T1', 'E4-T3'] -> ['E4-T1', 'E4-T3', 'E4-T8']
- E5 (epic): ['E0'] -> ['E0', 'E4']
- E5-T1: ['E2-T3', 'E1-T6'] -> ['E2-T5', 'E1-T6']
- E5-T10: ['E5-T9', 'E1-T7', 'E1-T8'] -> ['E5-T9', 'E1-T7', 'E1-T8', 'E4-T10']
- E5-T12: ['E5-T9', 'E4-T7'] -> ['E5-T9', 'E4-T7', 'E4-T9', 'E2-T11']
- E5-T13: ['E2-T8'] -> ['E2-T13', 'E4-T9', 'E5-T12']
- E5-T3: ['E4-T4', 'E4-T5', 'E4-T6', 'E5-T2'] -> ['E4-T4', 'E4-T5', 'E4-T6', 'E4-T10', 'E5-T2']
- E6-T1: ['E2-T2'] -> ['E2-T4', 'E2-T9']
- E6-T2: ['E0-T13'] -> ['E0-T13', 'E2-T9']
- E6-T3: ['E6-T1', 'E2-T4'] -> ['E6-T1', 'E2-T9']
- E6-T4: ['E2-T4'] -> ['E2-T9', 'E6-T1', 'E6-T2']
- E6-T5: ['E4-T8'] -> ['E4-T8', 'E6-T2']
- E6-T6: ['E5-T2'] -> ['E5-T2', 'E6-T2', 'E6-T3', 'E6-T4', 'E6-T5']
- E6-T7: ['E6-T1'] -> ['E6-T1', 'E6-T2', 'E6-T3', 'E6-T4', 'E6-T5']
- E7 (epic): ['E0', 'E2'] -> ['E0', 'E1', 'E2', 'E3', 'E4', 'E5', 'E6']
- E7-T11: ['E7-T5', 'E7-T15'] -> ['E7-T8', 'E7-T9', 'E7-T10', 'E2-T14']
- E7-T12: ['E7-T6', 'E7-T1'] -> ['E7-T1', 'E7-T10', 'E7-T11']
- E7-T13: ['E7-T7'] -> ['E7-T9', 'E7-T11', 'E7-T12', 'E4-T10']
- E7-T16: ['E7-T8'] -> ['E7-T13', 'E7-T14']
- E7-T17: [] -> ['E2-T14']
- E7-T18: ['E7-T8', 'E7-T9', 'E2-T4', 'E1-T4', 'E4-T2', 'E5-T2', 'E6-T1', 'E6-T2', 'E3-T1', 'E3-T3', 'E0-T8', 'E8-T8'] -> ['E7-T13', 'E7-T14', 'E7-T16', 'E2-T9', 'E1-T4', 'E4-T2', 'E5-T2', 'E6-T1', 'E6-T2', 'E3-T2', 'E3-T4', 'E0-T8', 'E7-T17', 'E2-T14']
- E7-T19: ['E5-T10', 'E7-T8'] -> ['E5-T10', 'E7-T13', 'E7-T14']
- E7-T20: ['E7-T9', 'E7-T3'] -> ['E7-T16', 'E7-T2']
- E7-T21: ['E7-T8'] -> ['E7-T13', 'E7-T14', 'E7-T15', 'E7-T16', 'E7-T18', 'E7-T19']
- E7-T23: ['E4-T9', 'E1-T3', 'E7-T5'] -> ['E4-T9', 'E1-T3', 'E7-T7', 'E4-T7', 'E7-T9']
- E7-T24: ['E7-T8', 'E1-T10', 'E4-T10'] -> ['E7-T13', 'E1-T10', 'E4-T10', 'E7-T23', 'E7-T15']
- E7-T5: ['E0-T13', 'E7-T4'] -> ['E0-T13', 'E7-T3']
- E7-T6: ['E7-T4'] -> ['E7-T3']
- E7-T8: ['E7-T2', 'E2-T10'] -> ['E2-T2']
- E8 (epic): ['E0'] -> ['E0', 'E1', 'E2', 'E3', 'E4', 'E5', 'E6', 'E7']
- E8-T2: ['E8-T1', 'E7-T6'] -> ['E8-T1', 'E7-T11']
- E8-T3: ['E8-T8', 'E7-T6'] -> ['E7-T17', 'E7-T11']
- E8-T6: ['E2-T6', 'E7-T9'] -> ['E2-T11', 'E7-T16', 'E8-T5']
