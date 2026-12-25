# Publish diff: v3.1 against 4f3ab18

| Key | Issue | Old title | New title | Body changed | File |
|---|---|---|---|---|---|
| E1-T8 | 409 | Add confidence gate with thresholds fitted on the golden set | Add confidence gate with thresholds fitted on the golden set | yes | context/finadvisor/epic/E1-rag-core/tickets/E1-T8-confidence-gate-fitted-on-golden-set.md |
| E2 | 355 | LLM gateway and answer workflow | LLM gateway and answer workflow | yes | context/finadvisor/epic/E2-llm-gateway/epic.md |
| E2-T1 | 374 | Spike S-C1: search_result spec, Haiku/Sonnet 5.5 citations, TTFT, rate tier | Spikes S-L1 and S-E1: answer, embed and rerank through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T1-spike-s-c1-citations-ttft-rate-tier.md |
| E2-T10 | 474 | - | Add Kong model egress routes /llm/* to the compose stack | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T10-kong-model-egress-service.md |
| E2-T11 | 475 | - | Replace Voyage embeddings with OpenAI embeddings through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T11-openai-embeddings-through-kong.md |
| E2-T12 | 476 | - | Replace Voyage rerank with luna scoring through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T12-luna-rerank-through-kong.md |
| E2-T2 | 375 | llm_gateway v0: GatewayRequest/GatewayEvent, Anthropic adapter, 2 breakpoints | llm_gateway v0: frozen types and OpenAI adapter through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T2-llm-gateway-v0-interface-freeze.md |
| E2-T3 | 382 | Cost meter, llm_ledger appends and record/replay cassettes | Cost meter, llm_ledger appends and OpenAI replay cassettes | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T3-cost-meter-ledger-cassettes.md |
| E2-T4 | 390 | Answer workflow (retrieve, answer, verify) and SSE mapper, 8 events, 15 s ping | Build the answer workflow and SSE mapper with the eight events | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T4-answer-workflow-sse-mapper.md |
| E2-T5 | 376 | Circuit breaker, tier degrade to Haiku then retrieval-only, concurrency slot | Circuit breaker, terra to luna to retrieval-only, concurrency slot | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T5-breaker-tier-degrade-concurrency.md |
| E2-T6 | 383 | Budget guard: $25/month hard stop on live calls, ledger export to persist bucket | Stop paid model calls at $25 a month and export the ledger | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T6-budget-guard-ledger-export.md |
| E2-T7 | 377 | Bedrock adapter stub behind BEDROCK_ENABLED, default off | Replace Bedrock stub: Ollama /llm/local, OLLAMA_ENABLED=false | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T7-bedrock-adapter-stub.md |
| E2-T8 | 378 | Langfuse generation spans from the gateway, capture off on sensitive spans | Add the langfuse-tracer Kong plugin for one generation per model call | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T8-langfuse-generation-spans.md |
| E2-T9 | 473 | - | Spike S-K1: Kong 3.9.5 model egress without a licence | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T9-spike-s-k1-kong-model-egress.md |
| E3 | 361 | SPA: login, streamed cited answer, Playwright | SPA: login, streamed cited answer, Playwright | no | context/finadvisor/epic/E3-spa/epic.md |
| E3-T1 | 433 | Cognito managed login with PKCE, tokens in memory | Cognito managed login with PKCE, tokens in memory | no | context/finadvisor/epic/E3-spa/tickets/E3-T1-cognito-managed-login-pkce-memory-tokens.md |
| E3-T2 | 434 | fetch-based SSE client with sentence-gated rendering | fetch-based SSE client with sentence-gated rendering | yes | context/finadvisor/epic/E3-spa/tickets/E3-T2-fetch-sse-client-sentence-gated-rendering.md |
| E3-T3 | 435 | Cited answer UI: sanitized markdown, citation panels | Cited answer UI: sanitized markdown, citation panels | yes | context/finadvisor/epic/E3-spa/tickets/E3-T3-cited-answer-ui-sanitized-markdown.md |
| E3-T4 | 437 | Degraded and refusal UI, disclaimer and licence footers | Degraded and refusal UI, disclaimer and licence footers | yes | context/finadvisor/epic/E3-spa/tickets/E3-T4-degraded-refusal-ui-footers.md |
| E3-T5 | 438 | Playwright specs: login, streamed cited answer, refusal, 401 | Playwright specs: login, streamed cited answer, refusal, 401 | no | context/finadvisor/epic/E3-spa/tickets/E3-T5-playwright-specs-login-answer-refusal-401.md |
| E3-T6 | 190 | Scaffold Vite + React 19 + TS frontend | Scaffold Vite + React 19 + TS frontend | no | context/finadvisor/epic/E3-spa/tickets/E3-T6-replace-next-js-14-with-a-vite-react-19-ts-scaff.md |
| E4 | 357 | Data platform | Data platform | yes | context/finadvisor/epic/E4-data-platform/epic.md |
| E4-T1 | 393 | Spike S-D1: Athena + dbt-athena and plain-Parquet erasure probe | Spike S-D1: Athena + dbt-athena and plain-Parquet erasure probe | no | context/finadvisor/epic/E4-data-platform/tickets/E4-T1-spike-s-d1-athena-dbt-parquet-erasure.md |
| E4-T10 | 403 | Erasure ledger, erase_subject, proof and drill | Erasure ledger, erase_subject, proof and drill | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T10-erasure-ledger-proof-drill.md |
| E4-T11 | 394 | Three synthetic firms overlay: tier, jurisdiction, honeytokens | Three synthetic firms overlay: tier, jurisdiction, honeytokens | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T11-synthetic-firms-overlay.md |
| E4-T2 | 395 | S2 eCFR Part 275 committed-file connector and ingest run-task | S2 eCFR Part 275 committed-file connector and ingest run-task | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T2-s2-ecfr-connector-ingest-run-task.md |
| E4-T3 | 396 | Connector protocol, HTTP fetch base, bronze sha256 and silver layers | Connector protocol, HTTP fetch base, bronze sha256 and silver layers | no | context/finadvisor/epic/E4-data-platform/tickets/E4-T3-connector-protocol-http-base-bronze-silver.md |
| E4-T4 | 397 | S3 EUR-Lex connector | S3 EUR-Lex connector | no | context/finadvisor/epic/E4-data-platform/tickets/E4-T4-s3-eurlex-connector.md |
| E4-T5 | 398 | S4 legislation.gov.uk connector | S4 legislation.gov.uk connector | no | context/finadvisor/epic/E4-data-platform/tickets/E4-T5-s4-legislation-gov-uk-connector.md |
| E4-T6 | 399 | S1 SEC 497K fund prospectus connector, 50-fund sample | S1 SEC 497K fund prospectus connector, 50-fund sample | no | context/finadvisor/epic/E4-data-platform/tickets/E4-T6-s1-sec-497k-connector.md |
| E4-T7 | 400 | Worker outbox relay (SKIP LOCKED) and the D28 contract | Worker outbox relay (SKIP LOCKED) and the D28 contract | no | context/finadvisor/epic/E4-data-platform/tickets/E4-T7-worker-outbox-relay-d28-contract.md |
| E4-T8 | 401 | Quarantine table and Pandera silver validation | Quarantine table and Pandera silver validation | no | context/finadvisor/epic/E4-data-platform/tickets/E4-T8-quarantine-pandera-silver-validation.md |
| E4-T9 | 402 | Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage | Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage | no | context/finadvisor/epic/E4-data-platform/tickets/E4-T9-athena-glue-dbt-gold-models.md |
| E5 | 358 | Evaluation and LLMOps (L-EVAL) | Evaluation and LLMOps (L-EVAL) | yes | context/finadvisor/epic/E5-evaluation-llmops/epic.md |
| E5-T1 | 405 | Build replay smoke harness: local target, 10 items, 0 live calls | Build replay smoke harness: local target, 10 items, 0 live calls | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T1-replay-smoke-harness-local-target.md |
| E5-T10 | 416 | Run the retrieval ladder A0-A3 with paired stats | Run the retrieval ladder A0-A3 with paired stats | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T10-ladder-run-a0-a3.md |
| E5-T11 | 417 | Add release gate, eval-run workflow and deterministic CI gate | Add release gate, eval-run workflow and deterministic CI gate | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T11-release-gate-eval-run-workflow.md |
| E5-T12 | 418 | Add online sampling and judge scoring on messages | Add online sampling and judge scoring on messages | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T12-online-sampling-and-judge-on-messages.md |
| E5-T13 | 406 | Make prompts Git-canonical with best-effort Langfuse mirror | Make prompts Git-canonical with best-effort Langfuse mirror | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T13-prompts-git-canonical-langfuse-mirror.md |
| E5-T2 | 407 | Add env target and freeze the eval report schema | Add env target and freeze the eval report schema | no | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T2-env-target-and-eval-report-schema.md |
| E5-T3 | 408 | Add golden schema, validator and golden-gen (Opus batch) | Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T3-golden-schema-validator-and-golden-gen.md |
| E5-T4 | 410 | Build labelling CLI: span-verify and judge-label modes | Build labelling CLI: span-verify and judge-label modes | no | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T4-labelling-cli-span-verify-and-judge-label.md |
| E5-T5 | 411 | HUMAN: span-verify 150 core golden items (~6 h) | HUMAN: span-verify 150 core golden items (~6 h) | no | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T5-human-span-verify-150-core-items.md |
| E5-T6 | 412 | Run the judge over 150 system outputs (Opus batch) | Run the judge over 150 system outputs with gpt-6.2-sol | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T6-judge-run-150-outputs-opus-batch.md |
| E5-T7 | 413 | HUMAN: label 150 judge outputs (~3-4 h) | HUMAN: label 150 judge outputs (~3-4 h) | no | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T7-human-judge-labels-150-outputs.md |
| E5-T8 | 414 | Build stats module: paired, cluster-aware, Holm m=3 | Build stats module: paired, cluster-aware, Holm m=3 | no | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T8-stats-module-paired-cluster-holm.md |
| E5-T9 | 415 | Calibrate judge: TPR and TNR >= 0.8 on 150 labels | Calibrate judge: TPR and TNR >= 0.8 on 150 labels | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T9-judge-calibration-tpr-tnr.md |
| E6 | 359 | Safety: verifiers, guards and safety eval sets | Safety: verifiers, guards and safety eval sets | yes | context/finadvisor/epic/E6-safety/epic.md |
| E6-T1 | 419 | Citation verifier bound to citation ranges | Citation verifier bound to source labels and quotes | yes | context/finadvisor/epic/E6-safety/tickets/E6-T1-citation-verifier-bound-to-ranges.md |
| E6-T2 | 420 | Input guard: Presidio, injection heuristics, spotlighting, disclaimer | Input guard: Presidio, injection heuristics, spotlighting, disclaimer | yes | context/finadvisor/epic/E6-safety/tickets/E6-T2-input-guard-presidio-injection-spotlight.md |
| E6-T3 | 421 | Numeric gate: every number must appear in cited text | Numeric gate: every number must appear in cited text | yes | context/finadvisor/epic/E6-safety/tickets/E6-T3-numeric-gate.md |
| E6-T4 | 422 | Sentence-buffered PII-out scan | Sentence-buffered PII-out scan | no | context/finadvisor/epic/E6-safety/tickets/E6-T4-sentence-buffered-pii-out-scan.md |
| E6-T5 | 423 | Ingest scan into quarantine | Ingest scan into quarantine | no | context/finadvisor/epic/E6-safety/tickets/E6-T5-ingest-scan-into-quarantine.md |
| E6-T6 | 424 | Injection ASR and PII eval sets with per-guard report | Injection ASR and PII eval sets with per-guard report | no | context/finadvisor/epic/E6-safety/tickets/E6-T6-injection-asr-and-pii-eval-sets.md |
| E6-T7 | 425 | Refusal policy, role policy, licence footers, OWASP map test | Refusal policy, role policy, licence footers, OWASP map test | yes | context/finadvisor/epic/E6-safety/tickets/E6-T7-refusal-role-policy-footers-owasp-map.md |
| E7 | 354 | Infrastructure and delivery | Infrastructure and delivery | yes | context/finadvisor/epic/E7-infra-and-delivery/epic.md |
| E7-T1 | 362 | Spike S-A1: CloudFront free plan, SSE and 30 s read timeout | Spike S-A1: CloudFront free plan, SSE and 30 s read timeout | no | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T1-spike-s-a1-cloudfront-sse.md |
| E7-T10 | 363 | PR CI v3 deltas: PG17 service, IaC checks, no Kafka | PR CI v3 deltas: PG17 service, IaC checks, no Kafka | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T10-pr-ci-v3-deltas.md |
| E7-T11 | 436 | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T11-skeleton-smoke-80-smoke.md |
| E7-T12 | 373 | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed | no | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T12-ttl-reaper.md |
| E7-T13 | 404 | reindex-drill and erasure-drill workflows | reindex-drill and erasure-drill workflows | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T13-reindex-and-erasure-drill-workflows.md |
| E7-T14 | 371 | Release and rollback: tagged release, task-definition rollback | Release and rollback: tagged release, task-definition rollback | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T14-release-and-rollback.md |
| E7-T15 | 43 | Kong 3.9.5 image and DB-less kong.yml | Kong edge routes and plugins in the DB-less kong.yml | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T15-kong-3-9-5-image-and-db-less-kong-yml.md |
| E7-T2 | 364 | Spike S-K1: Kong 3.9.5 SSE no-buffer and unlicensed OSS plugins | Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T2-spike-s-k1-kong-sse-plugins.md |
| E7-T3 | 365 | Spike: Lambda and EventBridge inside the AWS free plan | Spike: Lambda and EventBridge inside the AWS free plan | no | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T3-spike-lambda-eventbridge-free-plan.md |
| E7-T4 | 366 | Terraform bootstrap stack: state, ECR, OIDC roles, budgets | Terraform bootstrap stack: state, ECR, OIDC roles, budgets | no | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T4-terraform-bootstrap-stack.md |
| E7-T5 | 367 | Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM | Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T5-terraform-core-stack.md |
| E7-T6 | 368 | Terraform app: one ECS service, kong/api/worker task, ALB | Terraform app: one ECS service, kong/api/worker task, ALB | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T6-terraform-app-stack.md |
| E7-T7 | 369 | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T7-terraform-edge-stack.md |
| E7-T8 | 370 | env-up workflows 1a-1g: preflight to frontend and smoke hook | env-up workflows 1a-1g: preflight to frontend and smoke hook | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T8-env-up-workflows.md |
| E7-T9 | 372 | env-down and sweep: destroy in order, prove zero leftovers | env-down and sweep: destroy in order, prove zero leftovers | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T9-env-down-and-sweep.md |
| E8 | 360 | Observability and spend control | Observability and spend control | yes | context/finadvisor/epic/E8-observability/epic.md |
| E8-T1 | 426 | Spike S-O1: OTLP with SigV4 to X-Ray from Python | Spike S-O1: OTLP with SigV4 to X-Ray from Python | no | context/finadvisor/epic/E8-observability/tickets/E8-T1-spike-s-o1-otlp-sigv4-to-xray.md |
| E8-T2 | 427 | OTel tracing to X-Ray with ADOT then logs-only fallback | OTel tracing to X-Ray with ADOT then logs-only fallback | yes | context/finadvisor/epic/E8-observability/tickets/E8-T2-otel-tracing-to-xray.md |
| E8-T3 | 428 | EMF metrics (max 10 names) and one dashboard | EMF metrics (max 10 names) and one dashboard | no | context/finadvisor/epic/E8-observability/tickets/E8-T3-emf-metrics-and-dashboard.md |
| E8-T4 | 429 | Four CloudWatch alarms and SLO checks to the SNS topic | Four CloudWatch alarms and SLO checks to the SNS topic | no | context/finadvisor/epic/E8-observability/tickets/E8-T4-four-alarms-and-slos.md |
| E8-T5 | 430 | Langfuse unit counter and sampler for the Hobby budget | Langfuse unit counter and sampler for the Hobby budget | yes | context/finadvisor/epic/E8-observability/tickets/E8-T5-langfuse-unit-counter-and-sampler.md |
| E8-T6 | 431 | Spend ledger export and preflight check at env-down | Spend ledger export and preflight check at env-down | yes | context/finadvisor/epic/E8-observability/tickets/E8-T6-spend-ledger-export-at-env-down.md |
| E8-T7 | 432 | readyz v3 checks: RLS, pgvector, keys, verifier, JWKS | readyz v3 checks: RLS, pgvector, keys, verifier, JWKS | yes | context/finadvisor/epic/E8-observability/tickets/E8-T7-readyz-v3-checks.md |
| E8-T8 | 207 | Structured JSON logging with redaction processor | Structured JSON logging with redaction processor | yes | context/finadvisor/epic/E8-observability/tickets/E8-T8-structured-json-logging-with-redaction-processor.md |
| - | - | - | - | yes | context/finadvisor/epic/README.md |
| - | - | - | - | yes | context/finadvisor/epic/plan.md |

## New tickets (no issue yet)

- E2-T10: Add Kong model egress routes /llm/* to the compose stack (size M, depends on E2-T9; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T10-kong-model-egress-service.md)
- E2-T11: Replace Voyage embeddings with OpenAI embeddings through Kong (size M, depends on E2-T3; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T11-openai-embeddings-through-kong.md)
- E2-T12: Replace Voyage rerank with luna scoring through Kong (size M, depends on E2-T11; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T12-luna-rerank-through-kong.md)
- E2-T9: Spike S-K1: Kong 3.9.5 model egress without a licence (size S, depends on -; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T9-spike-s-k1-kong-model-egress.md)

## depends_on changes

- E2 (epic): ['E0'] -> ['E0', 'E1']
- E2-T1: [] -> ['E2-T10']
- E2-T2: ['E0-T13', 'E2-T1'] -> ['E2-T1']
- E2-T3: ['E2-T2', 'E1-T2'] -> ['E2-T2']
- E2-T4: ['E2-T2', 'E1-T6'] -> ['E2-T2', 'E2-T12']
- E2-T5: ['E2-T2'] -> ['E2-T2', 'E2-T4']
- E2-T6: ['E2-T3'] -> ['E2-T3', 'E2-T4', 'E2-T11', 'E2-T12']
- E2-T8: ['E2-T2', 'E0-T8'] -> ['E2-T10', 'E2-T3']
- E7 (epic): ['E0'] -> ['E0', 'E2']
- E7-T15: ['E7-T2'] -> ['E7-T2', 'E2-T10']
