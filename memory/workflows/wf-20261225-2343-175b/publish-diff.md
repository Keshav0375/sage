# Publish diff: v3.2 against 3e3459d

| Key | Issue | Old title | New title | Body changed | File |
|---|---|---|---|---|---|
| E0-T7 | 8 | Remove LiteLLM and Kong resources from Terraform | Remove LiteLLM and Kong resources from Terraform | yes | context/finadvisor/epic/E0-foundation/tickets/E0-T7-remove-litellm-and-kong-resources-from-terraform.md |
| E1 | 356 | RAG core: schema, RLS, identity, retrieval, gate, cache | RAG core: schema, RLS, identity, retrieval, gate, cache | yes | context/finadvisor/epic/E1-rag-core/epic.md |
| E1-T10 | 388 | Add embedding generations with active-pointer switch and rollback | Add embedding generations with active-pointer switch and rollback | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T10-embedding-generations-active-pointer-switch.md |
| E1-T12 | 380 | Spike S-C2: Cognito same email in two tenants, custom claim | Spike S-C2: Cognito same email in two tenants, custom claim | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T12-spike-s-c2-cognito-same-email-claim.md |
| E1-T2 | 381 | Add v3 Alembic migrations: tenants, bitemporal chunks, indexes | Add v3 Alembic migrations: tenants, bitemporal chunks, indexes | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T2-v3-migrations-tenancy-bitemporal-vector-fts.md |
| E1-T3 | 384 | Create four DB roles, FORCE RLS on every table, leak matrix | Create four DB roles, FORCE RLS on every table, leak matrix | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T3-four-roles-force-rls-and-leak-matrix.md |
| E1-T4 | 385 | Verify Cognito JWTs with PyJWT and set the tenant session | Verify Cognito JWTs with PyJWT and set the tenant session | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T4-cognito-jwt-verify-and-principal-session.md |
| E1-T5 | 387 | Add Voyage voyage-4 embed client with sha256 embedding cache | Add Voyage voyage-4 embed client with sha256 embedding cache | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T5-voyage-embed-client-with-sha256-cache.md |
| E1-T6 | 389 | Build hybrid dense+FTS RRF retrieval and freeze the Retriever schema | Build hybrid dense+FTS RRF retrieval and freeze the Retriever schema | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T6-hybrid-retrieval-sql-and-retriever-schema.md |
| E1-T8 | 409 | Add confidence gate with thresholds fitted on the golden set | Add confidence gate with thresholds fitted on the golden set | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T8-confidence-gate-fitted-on-golden-set.md |
| E1-T9 | 392 | Add Postgres answer cache with exact sha256 key and 24 h TTL | Add Postgres answer cache with exact sha256 key and 24 h TTL | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T9-postgres-answer-cache-exact-sha256-ttl.md |
| E2 | 355 | LLM gateway and answer workflow | LLM gateway and answer workflow | yes | context/finadvisor/epic/E2-llm-gateway/epic.md |
| E2-T1 | 473 | Spike S-K1: Kong 3.9.5 model egress without a licence | Spike S-K1: Kong 3.9.5 model egress without a licence | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T1-spike-s-k1-kong-model-egress.md |
| E2-T10 | 376 | Circuit breaker, terra to luna to retrieval-only, concurrency slot | Circuit breaker, terra to luna to retrieval-only, concurrency slot | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T10-breaker-tier-degrade-concurrency.md |
| E2-T11 | 383 | Stop paid model calls at $25 a month and export the ledger | Per-tenant monthly budgets and ledger export | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T11-budget-guard-ledger-export.md |
| E2-T12 | - | - | Limit requests per user and tenant in the api | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T12-api-request-limits.md |
| E2-T13 | 378 | Add the langfuse-tracer Kong plugin for one generation per model call | Add the langfuse-tracer Kong plugin for one generation per model call | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T13-langfuse-generation-spans.md |
| E2-T2 | 474 | Add Kong model egress routes /llm/* to the compose stack | Add Kong model egress routes /llm/* to the compose stack | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T2-kong-model-egress-service.md |
| E2-T3 | 374 | Spikes S-L1 and S-E1: answer, embed and rerank through Kong | Spikes S-L1 and S-E1: answer, embed and rerank through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T3-spike-s-c1-citations-ttft-rate-tier.md |
| E2-T4 | 375 | llm_gateway v0: frozen types and OpenAI adapter through Kong | llm_gateway v0: frozen types and OpenAI adapter through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T4-llm-gateway-v0-interface-freeze.md |
| E2-T5 | 382 | Cost meter, llm_ledger appends and OpenAI replay cassettes | Cost meter, llm_ledger appends and OpenAI replay cassettes | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T5-cost-meter-ledger-cassettes.md |
| E2-T6 | 475 | Replace Voyage embeddings with OpenAI embeddings through Kong | Replace Voyage embeddings with OpenAI embeddings through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T6-openai-embeddings-through-kong.md |
| E2-T7 | 476 | Replace Voyage rerank with luna scoring through Kong | Replace Voyage rerank with luna scoring through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T7-luna-rerank-through-kong.md |
| E2-T8 | - | - | Add Valkey to compose and CI, and move the answer cache to it | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md |
| E2-T9 | 390 | Build the answer workflow and SSE mapper with the eight events | Build the answer workflow and SSE mapper with the eight events | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T9-answer-workflow-sse-mapper.md |
| E3 | 361 | SPA: login, streamed cited answer, Playwright | SPA: login, streamed cited answer, Playwright | yes | context/finadvisor/epic/E3-spa/epic.md |
| E3-T1 | 190 | Scaffold Vite + React 19 + TS frontend | Scaffold Vite + React 19 + TS frontend | yes | context/finadvisor/epic/E3-spa/tickets/E3-T1-replace-next-js-14-with-a-vite-react-19-ts-scaff.md |
| E3-T2 | 433 | Cognito managed login with PKCE, tokens in memory | Cognito managed login with PKCE, tokens in memory | no | context/finadvisor/epic/E3-spa/tickets/E3-T2-cognito-managed-login-pkce-memory-tokens.md |
| E3-T3 | 434 | fetch-based SSE client with sentence-gated rendering | fetch-based SSE client with sentence-gated rendering | yes | context/finadvisor/epic/E3-spa/tickets/E3-T3-fetch-sse-client-sentence-gated-rendering.md |
| E3-T4 | 435 | Cited answer UI: sanitized markdown, citation panels | Cited answer UI: sanitized markdown, citation panels | yes | context/finadvisor/epic/E3-spa/tickets/E3-T4-cited-answer-ui-sanitized-markdown.md |
| E3-T5 | 437 | Degraded and refusal UI, disclaimer and licence footers | Degraded and refusal UI, disclaimer and licence footers | yes | context/finadvisor/epic/E3-spa/tickets/E3-T5-degraded-refusal-ui-footers.md |
| E3-T6 | 438 | Playwright specs: login, streamed cited answer, refusal, 401 | Playwright specs: login, streamed cited answer, refusal, 401 | yes | context/finadvisor/epic/E3-spa/tickets/E3-T6-playwright-specs-login-answer-refusal-401.md |
| E4 | 357 | Data platform | Data platform | yes | context/finadvisor/epic/E4-data-platform/epic.md |
| E4-T10 | 394 | Three synthetic firms overlay: tier, jurisdiction, honeytokens | Three synthetic firms overlay: tier, jurisdiction, honeytokens | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T10-synthetic-firms-overlay.md |
| E4-T11 | - | - | Delete old messages and published outbox rows in batches | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T11-retention-batch-delete.md |
| E4-T2 | 395 | S2 eCFR Part 275 committed-file connector and ingest run-task | S2 eCFR Part 275 committed-file connector and ingest run-task | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T2-s2-ecfr-connector-ingest-run-task.md |
| E4-T7 | 400 | Worker outbox relay (SKIP LOCKED) and the D28 contract | Worker outbox relay (SKIP LOCKED) and the D28 contract | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T7-worker-outbox-relay-d28-contract.md |
| E4-T9 | 402 | Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage | Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T9-athena-glue-dbt-gold-models.md |
| E5 | 358 | Evaluation and LLMOps (L-EVAL) | Evaluation and LLMOps (L-EVAL) | yes | context/finadvisor/epic/E5-evaluation-llmops/epic.md |
| E5-T1 | 405 | Build replay smoke harness: local target, 10 items, 0 live calls | Build replay smoke harness: local target, 10 items, 0 live calls | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T1-replay-smoke-harness-local-target.md |
| E5-T10 | 416 | Run the retrieval ladder A0-A3 with paired stats | Run the retrieval ladder A0-A3 with paired stats | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T10-ladder-run-a0-a3.md |
| E5-T11 | 418 | Add online sampling and judge scoring on messages | Add online sampling and judge scoring on messages | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T11-online-sampling-and-judge-on-messages.md |
| E5-T12 | 406 | Make prompts Git-canonical with best-effort Langfuse mirror | Make prompts Git-canonical with best-effort Langfuse mirror | no | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T12-prompts-git-canonical-langfuse-mirror.md |
| E5-T2 | 407 | Add env target and freeze the eval report schema | Add env target and freeze the eval report schema | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T2-env-target-and-eval-report-schema.md |
| E5-T3 | 408 | Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong | Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T3-golden-schema-validator-and-golden-gen.md |
| E5-T9 | 415 | Calibrate judge: TPR and TNR >= 0.8 on 150 labels | Calibrate judge: TPR and TNR >= 0.8 on 150 labels | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T9-judge-calibration-tpr-tnr.md |
| E6 | 359 | Safety: verifiers, guards and safety eval sets | Safety: verifiers, guards and safety eval sets | yes | context/finadvisor/epic/E6-safety/epic.md |
| E6-T1 | 419 | Citation verifier bound to source labels and quotes | Citation verifier bound to source labels and quotes | yes | context/finadvisor/epic/E6-safety/tickets/E6-T1-citation-verifier-bound-to-ranges.md |
| E6-T2 | 420 | Input guard: Presidio, injection heuristics, spotlighting, disclaimer | Input guard: Presidio, injection heuristics, spotlighting, disclaimer | yes | context/finadvisor/epic/E6-safety/tickets/E6-T2-input-guard-presidio-injection-spotlight.md |
| E6-T3 | 421 | Numeric gate: every number must appear in cited text | Numeric gate: every number must appear in cited text | yes | context/finadvisor/epic/E6-safety/tickets/E6-T3-numeric-gate.md |
| E6-T4 | 422 | Sentence-buffered PII-out scan | Sentence-buffered PII-out scan | yes | context/finadvisor/epic/E6-safety/tickets/E6-T4-sentence-buffered-pii-out-scan.md |
| E6-T7 | 425 | Refusal policy, role policy, licence footers, OWASP map test | Refusal policy, role policy, licence footers, OWASP map test | yes | context/finadvisor/epic/E6-safety/tickets/E6-T7-refusal-role-policy-footers-owasp-map.md |
| E7 | 354 | Infrastructure and delivery | Infrastructure and delivery | yes | context/finadvisor/epic/E7-infra-and-delivery/epic.md |
| E7-T1 | 362 | Spike S-A1: CloudFront free plan, SSE and 30 s read timeout | Spike S-A1: CloudFront free plan, SSE and 30 s read timeout | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T1-spike-s-a1-cloudfront-sse.md |
| E7-T10 | 370 | env-up workflows 1a-1g: preflight to frontend and smoke hook | env-up workflows 1a-1g: preflight to frontend and smoke hook | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T10-env-up-workflows.md |
| E7-T11 | 372 | env-down and sweep: destroy in order, prove zero leftovers | env-down and sweep: destroy in order, prove zero leftovers | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T11-env-down-and-sweep.md |
| E7-T12 | 207 | Structured JSON logging with redaction processor | Structured JSON logging with redaction processor | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T12-structured-json-logging-with-redaction-processor.md |
| E7-T13 | 436 | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T13-skeleton-smoke-80-smoke.md |
| E7-T14 | 417 | Add release gate, eval-run workflow and deterministic CI gate | Add release gate, eval-run workflow and deterministic CI gate | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T14-release-gate-eval-run-workflow.md |
| E7-T15 | 373 | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T15-ttl-reaper.md |
| E7-T16 | 371 | Release and rollback: tagged release, task-definition rollback | Release and rollback: tagged release, task-definition rollback | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T16-release-and-rollback.md |
| E7-T17 | 403 | Erasure ledger, erase_subject, proof and drill | Erasure ledger, erase_subject, proof and drill | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T17-erasure-ledger-proof-drill.md |
| E7-T18 | 404 | reindex-drill and erasure-drill workflows | reindex-drill and erasure-drill workflows | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T18-reindex-and-erasure-drill-workflows.md |
| E7-T19 | - | - | Replay erasures from S3 after a database restore | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T19-erasure-replay-after-restore.md |
| E7-T2 | 364 | Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins | Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T2-spike-s-k1-kong-sse-plugins.md |
| E7-T20 | - | - | Create the prod AWS account stack and block destroy tools | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T20-prod-account-stack.md |
| E7-T21 | - | - | Terraform prod data: RDS Multi-AZ with backups and ElastiCache Valkey | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T21-terraform-prod-data.md |
| E7-T22 | - | - | Terraform prod app: tasks in 2 zones, autoscaling, scheduled floor | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T22-terraform-prod-app.md |
| E7-T23 | - | - | Prod edge: own domain, HTTPS to the origin and a WAF rate rule | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T23-prod-edge-https.md |
| E7-T24 | - | - | Add the restore drill: point-in-time restore and erasure replay | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T24-restore-drill.md |
| E7-T3 | 365 | Spike: Lambda and EventBridge inside the AWS free plan | Spike: Lambda and EventBridge inside the AWS free plan | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T3-spike-lambda-eventbridge-free-plan.md |
| E7-T4 | 366 | Terraform bootstrap stack: state, ECR, OIDC roles, budgets | Terraform bootstrap stack: state, ECR, OIDC roles, budgets | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T4-terraform-bootstrap-stack.md |
| E7-T5 | 367 | Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM | Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T5-terraform-core-stack.md |
| E7-T6 | 363 | PR CI v3 deltas: PG17 service, IaC checks, no Kafka | PR CI v3 deltas: PG17 service, IaC checks, no Kafka | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T6-pr-ci-v3-deltas.md |
| E7-T7 | 43 | Kong edge routes and plugins in the DB-less kong.yml | Kong edge routes and plugins in the DB-less kong.yml | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T7-kong-3-9-5-image-and-db-less-kong-yml.md |
| E7-T8 | 368 | Terraform app: one ECS service, kong/api/worker task, ALB | Terraform app: one ECS service, kong/api/worker task, ALB | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T8-terraform-app-stack.md |
| E7-T9 | 369 | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T9-terraform-edge-stack.md |
| E8 | 360 | Observability and spend control | Observability and spend control | yes | context/finadvisor/epic/E8-observability/epic.md |
| E8-T1 | 426 | Spike S-O1: OTLP with SigV4 to X-Ray from Python | Spike S-O1: OTLP with SigV4 to X-Ray from Python | yes | context/finadvisor/epic/E8-observability/tickets/E8-T1-spike-s-o1-otlp-sigv4-to-xray.md |
| E8-T10 | - | - | Load test prod with a stub OpenAI, a task kill and a Valkey failover | yes | context/finadvisor/epic/E8-observability/tickets/E8-T10-load-test.md |
| E8-T2 | 427 | OTel tracing to X-Ray with ADOT then logs-only fallback | OTel tracing to X-Ray with ADOT then logs-only fallback | yes | context/finadvisor/epic/E8-observability/tickets/E8-T2-otel-tracing-to-xray.md |
| E8-T3 | 428 | EMF metrics (max 10 names) and one dashboard | EMF metrics (max 10 names) and one dashboard | yes | context/finadvisor/epic/E8-observability/tickets/E8-T3-emf-metrics-and-dashboard.md |
| E8-T4 | 429 | Four CloudWatch alarms and SLO checks to the SNS topic | Four CloudWatch alarms and SLO checks to the SNS topic | yes | context/finadvisor/epic/E8-observability/tickets/E8-T4-four-alarms-and-slos.md |
| E8-T5 | 430 | Langfuse unit counter and sampler for the Hobby budget | Langfuse unit counter and sampler for the Hobby budget | yes | context/finadvisor/epic/E8-observability/tickets/E8-T5-langfuse-unit-counter-and-sampler.md |
| E8-T6 | 431 | Spend ledger export and preflight check at env-down | Spend ledger export and preflight check at env-down | yes | context/finadvisor/epic/E8-observability/tickets/E8-T6-spend-ledger-export-at-env-down.md |
| E8-T7 | 432 | readyz v3 checks: RLS, pgvector, keys, verifier, JWKS | readyz v3 checks: RLS, pgvector, keys, verifier, JWKS | yes | context/finadvisor/epic/E8-observability/tickets/E8-T7-readyz-v3-checks.md |
| E8-T8 | - | - | Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling | yes | context/finadvisor/epic/E8-observability/tickets/E8-T8-prod-alarms-and-langfuse-sampling.md |
| E8-T9 | - | - | Add the deploy-prod workflow with approval and alarm rollback | yes | context/finadvisor/epic/E8-observability/tickets/E8-T9-deploy-prod-workflow.md |
| - | - | - | - | yes | context/finadvisor/epic/README.md |
| - | - | - | - | yes | context/finadvisor/epic/plan.md |
| - | - | - | - | yes | context/finadvisor/epic/ticket-renumber.md |
| - | - | - | - | yes | context/finadvisor/epic/v2-ticket-map.md |

## New tickets (no issue yet)

- E2-T12: Limit requests per user and tenant in the api (size S, depends on E2-T9, E2-T8; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T12-api-request-limits.md)
- E2-T8: Add Valkey to compose and CI, and move the answer cache to it (size M, depends on -; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md)
- E4-T11: Delete old messages and published outbox rows in batches (size S, depends on E4-T7; context/finadvisor/epic/E4-data-platform/tickets/E4-T11-retention-batch-delete.md)
- E7-T19: Replay erasures from S3 after a database restore (size S, depends on E7-T17; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T19-erasure-replay-after-restore.md)
- E7-T20: Create the prod AWS account stack and block destroy tools (size M, depends on E7-T4, E7-T11; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T20-prod-account-stack.md)
- E7-T21: Terraform prod data: RDS Multi-AZ with backups and ElastiCache Valkey (size M, depends on E7-T5, E7-T20; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T21-terraform-prod-data.md)
- E7-T22: Terraform prod app: tasks in 2 zones, autoscaling, scheduled floor (size M, depends on E7-T8, E7-T21; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T22-terraform-prod-app.md)
- E7-T23: Prod edge: own domain, HTTPS to the origin and a WAF rate rule (size S, depends on E7-T9, E7-T22; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T23-prod-edge-https.md)
- E7-T24: Add the restore drill: point-in-time restore and erasure replay (size M, depends on E7-T21, E7-T22, E7-T19; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T24-restore-drill.md)
- E8-T10: Load test prod with a stub OpenAI, a task kill and a Valkey failover (size M, depends on E7-T23, E8-T9, E2-T10, E2-T11, E2-T12; context/finadvisor/epic/E8-observability/tickets/E8-T10-load-test.md)
- E8-T8: Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling (size M, depends on E8-T4, E8-T5, E7-T22; context/finadvisor/epic/E8-observability/tickets/E8-T8-prod-alarms-and-langfuse-sampling.md)
- E8-T9: Add the deploy-prod workflow with approval and alarm rollback (size M, depends on E7-T16, E7-T22, E8-T4, E8-T8; context/finadvisor/epic/E8-observability/tickets/E8-T9-deploy-prod-workflow.md)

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
- E4-T10: ['E1-T3'] -> ['E1-T3', 'E2-T11']
- E4-T2: ['E1-T2', 'E1-T5'] -> ['E1-T2', 'E1-T5', 'E2-T11']
- E4-T7: ['E4-T3'] -> ['E4-T3', 'E2-T9', 'E2-T8']
- E5-T1: ['E2-T3', 'E1-T6'] -> ['E2-T5', 'E1-T6']
- E5-T11: ['E5-T9', 'E4-T7'] -> ['E5-T9', 'E4-T7', 'E2-T11']
- E5-T12: ['E2-T8'] -> ['E2-T13']
- E6-T1: ['E2-T2'] -> ['E2-T4']
- E6-T3: ['E6-T1', 'E2-T4'] -> ['E6-T1', 'E2-T9']
- E6-T4: ['E2-T4'] -> ['E2-T9']
- E7-T10: ['E7-T7'] -> ['E7-T9']
- E7-T11: ['E7-T8'] -> ['E7-T10']
- E7-T13: ['E7-T8', 'E7-T9', 'E2-T4', 'E1-T4', 'E4-T2', 'E5-T2', 'E6-T1', 'E6-T2', 'E3-T1', 'E3-T3', 'E0-T8', 'E8-T8'] -> ['E7-T10', 'E7-T11', 'E2-T9', 'E1-T4', 'E4-T2', 'E5-T2', 'E6-T1', 'E6-T2', 'E3-T2', 'E3-T4', 'E0-T8', 'E7-T12']
- E7-T14: ['E5-T10', 'E7-T8'] -> ['E5-T10', 'E7-T10']
- E7-T15: ['E7-T9', 'E7-T3'] -> ['E7-T11', 'E7-T3']
- E7-T16: ['E7-T8'] -> ['E7-T10']
- E7-T17: ['E4-T9', 'E1-T3', 'E7-T5'] -> ['E4-T9', 'E1-T3', 'E7-T5', 'E4-T7']
- E7-T18: ['E7-T8', 'E1-T10', 'E4-T10'] -> ['E7-T10', 'E1-T10', 'E7-T17']
- E7-T7: ['E7-T2', 'E2-T10'] -> ['E7-T2', 'E2-T2']
- E7-T8: ['E7-T5', 'E7-T15'] -> ['E7-T5', 'E7-T7']
- E7-T9: ['E7-T6', 'E7-T1'] -> ['E7-T8', 'E7-T1']
- E8-T2: ['E8-T1', 'E7-T6'] -> ['E8-T1', 'E7-T8']
- E8-T3: ['E8-T8', 'E7-T6'] -> ['E7-T12', 'E7-T8']
- E8-T6: ['E2-T6', 'E7-T9'] -> ['E2-T11', 'E7-T11']
