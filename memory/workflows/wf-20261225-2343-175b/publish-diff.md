# Publish diff: v3.2 against 3e3459d

| Key | Issue | Old title | New title | Body changed | File |
|---|---|---|---|---|---|
| E2 | 355 | LLM gateway and answer workflow | LLM gateway and answer workflow | yes | context/finadvisor/epic/E2-llm-gateway/epic.md |
| E2-T1 | 374 | Spikes S-L1 and S-E1: answer, embed and rerank through Kong | Spikes S-L1 and S-E1: answer, embed and rerank through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T1-spike-s-c1-citations-ttft-rate-tier.md |
| E2-T10 | 474 | Add Kong model egress routes /llm/* to the compose stack | Add Kong model egress routes /llm/* to the compose stack | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T10-kong-model-egress-service.md |
| E2-T11 | 475 | Replace Voyage embeddings with OpenAI embeddings through Kong | Replace Voyage embeddings with OpenAI embeddings through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T11-openai-embeddings-through-kong.md |
| E2-T12 | 476 | Replace Voyage rerank with luna scoring through Kong | Replace Voyage rerank with luna scoring through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T12-luna-rerank-through-kong.md |
| E2-T13 | - | - | Add Valkey to compose and CI, and move the answer cache to it | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T13-valkey-and-answer-cache-move.md |
| E2-T14 | - | - | Limit requests per user and tenant in the api | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T14-api-request-limits.md |
| E2-T2 | 375 | llm_gateway v0: frozen types and OpenAI adapter through Kong | llm_gateway v0: frozen types and OpenAI adapter through Kong | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T2-llm-gateway-v0-interface-freeze.md |
| E2-T3 | 382 | Cost meter, llm_ledger appends and OpenAI replay cassettes | Cost meter, llm_ledger appends and OpenAI replay cassettes | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T3-cost-meter-ledger-cassettes.md |
| E2-T4 | 390 | Build the answer workflow and SSE mapper with the eight events | Build the answer workflow and SSE mapper with the eight events | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T4-answer-workflow-sse-mapper.md |
| E2-T5 | 376 | Circuit breaker, terra to luna to retrieval-only, concurrency slot | Circuit breaker, terra to luna to retrieval-only, concurrency slot | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T5-breaker-tier-degrade-concurrency.md |
| E2-T6 | 383 | Stop paid model calls at $25 a month and export the ledger | Per-tenant monthly budgets and ledger export | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T6-budget-guard-ledger-export.md |
| E2-T8 | 378 | Add the langfuse-tracer Kong plugin for one generation per model call | Add the langfuse-tracer Kong plugin for one generation per model call | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T8-langfuse-generation-spans.md |
| E2-T9 | 473 | Spike S-K1: Kong 3.9.5 model egress without a licence | Spike S-K1: Kong 3.9.5 model egress without a licence | yes | context/finadvisor/epic/E2-llm-gateway/tickets/E2-T9-spike-s-k1-kong-model-egress.md |
| E3 | 361 | SPA: login, streamed cited answer, Playwright | SPA: login, streamed cited answer, Playwright | yes | context/finadvisor/epic/E3-spa/epic.md |
| E3-T2 | 434 | fetch-based SSE client with sentence-gated rendering | fetch-based SSE client with sentence-gated rendering | yes | context/finadvisor/epic/E3-spa/tickets/E3-T2-fetch-sse-client-sentence-gated-rendering.md |
| E3-T4 | 437 | Degraded and refusal UI, disclaimer and licence footers | Degraded and refusal UI, disclaimer and licence footers | yes | context/finadvisor/epic/E3-spa/tickets/E3-T4-degraded-refusal-ui-footers.md |
| E4 | 357 | Data platform | Data platform | yes | context/finadvisor/epic/E4-data-platform/epic.md |
| E4-T10 | 403 | Erasure ledger, erase_subject, proof and drill | Erasure ledger, erase_subject, proof and drill | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T10-erasure-ledger-proof-drill.md |
| E4-T11 | 394 | Three synthetic firms overlay: tier, jurisdiction, honeytokens | Three synthetic firms overlay: tier, jurisdiction, honeytokens | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T11-synthetic-firms-overlay.md |
| E4-T12 | - | - | Replay erasures from S3 after a database restore | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T12-erasure-replay-after-restore.md |
| E4-T13 | - | - | Delete old messages and published outbox rows in batches | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T13-retention-batch-delete.md |
| E4-T2 | 395 | S2 eCFR Part 275 committed-file connector and ingest run-task | S2 eCFR Part 275 committed-file connector and ingest run-task | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T2-s2-ecfr-connector-ingest-run-task.md |
| E4-T7 | 400 | Worker outbox relay (SKIP LOCKED) and the D28 contract | Worker outbox relay (SKIP LOCKED) and the D28 contract | yes | context/finadvisor/epic/E4-data-platform/tickets/E4-T7-worker-outbox-relay-d28-contract.md |
| E5 | 358 | Evaluation and LLMOps (L-EVAL) | Evaluation and LLMOps (L-EVAL) | yes | context/finadvisor/epic/E5-evaluation-llmops/epic.md |
| E5-T10 | 416 | Run the retrieval ladder A0-A3 with paired stats | Run the retrieval ladder A0-A3 with paired stats | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T10-ladder-run-a0-a3.md |
| E5-T11 | 417 | Add release gate, eval-run workflow and deterministic CI gate | Add release gate, eval-run workflow and deterministic CI gate | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T11-release-gate-eval-run-workflow.md |
| E5-T12 | 418 | Add online sampling and judge scoring on messages | Add online sampling and judge scoring on messages | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T12-online-sampling-and-judge-on-messages.md |
| E5-T3 | 408 | Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong | Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong | yes | context/finadvisor/epic/E5-evaluation-llmops/tickets/E5-T3-golden-schema-validator-and-golden-gen.md |
| E6 | 359 | Safety: verifiers, guards and safety eval sets | Safety: verifiers, guards and safety eval sets | yes | context/finadvisor/epic/E6-safety/epic.md |
| E6-T1 | 419 | Citation verifier bound to source labels and quotes | Citation verifier bound to source labels and quotes | yes | context/finadvisor/epic/E6-safety/tickets/E6-T1-citation-verifier-bound-to-ranges.md |
| E6-T2 | 420 | Input guard: Presidio, injection heuristics, spotlighting, disclaimer | Input guard: Presidio, injection heuristics, spotlighting, disclaimer | yes | context/finadvisor/epic/E6-safety/tickets/E6-T2-input-guard-presidio-injection-spotlight.md |
| E7 | 354 | Infrastructure and delivery | Infrastructure and delivery | yes | context/finadvisor/epic/E7-infra-and-delivery/epic.md |
| E7-T11 | 436 | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T11-skeleton-smoke-80-smoke.md |
| E7-T12 | 373 | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T12-ttl-reaper.md |
| E7-T15 | 43 | Kong edge routes and plugins in the DB-less kong.yml | Kong edge routes and plugins in the DB-less kong.yml | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T15-kong-3-9-5-image-and-db-less-kong-yml.md |
| E7-T16 | - | - | Create the prod AWS account stack and block destroy tools | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T16-prod-account-stack.md |
| E7-T17 | - | - | Terraform prod data: RDS Multi-AZ with backups and ElastiCache Valkey | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T17-terraform-prod-data.md |
| E7-T18 | - | - | Terraform prod app: tasks in 2 zones, autoscaling, scheduled floor | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T18-terraform-prod-app.md |
| E7-T19 | - | - | Prod edge: own domain, HTTPS to the origin and a WAF rate rule | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T19-prod-edge-https.md |
| E7-T2 | 364 | Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins | Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T2-spike-s-k1-kong-sse-plugins.md |
| E7-T20 | - | - | Add the deploy-prod workflow with approval and alarm rollback | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T20-deploy-prod-workflow.md |
| E7-T21 | - | - | Add the restore drill: point-in-time restore and erasure replay | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T21-restore-drill.md |
| E7-T22 | - | - | Load test prod with a stub OpenAI, a task kill and a Valkey failover | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T22-load-test.md |
| E7-T5 | 367 | Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM | Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T5-terraform-core-stack.md |
| E7-T6 | 368 | Terraform app: one ECS service, kong/api/worker task, ALB | Terraform app: one ECS service, kong/api/worker task, ALB | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T6-terraform-app-stack.md |
| E7-T8 | 370 | env-up workflows 1a-1g: preflight to frontend and smoke hook | env-up workflows 1a-1g: preflight to frontend and smoke hook | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T8-env-up-workflows.md |
| E7-T9 | 372 | env-down and sweep: destroy in order, prove zero leftovers | env-down and sweep: destroy in order, prove zero leftovers | yes | context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T9-env-down-and-sweep.md |
| E8 | 360 | Observability and spend control | Observability and spend control | yes | context/finadvisor/epic/E8-observability/epic.md |
| E8-T3 | 428 | EMF metrics (max 10 names) and one dashboard | EMF metrics (max 10 names) and one dashboard | yes | context/finadvisor/epic/E8-observability/tickets/E8-T3-emf-metrics-and-dashboard.md |
| E8-T4 | 429 | Four CloudWatch alarms and SLO checks to the SNS topic | Four CloudWatch alarms and SLO checks to the SNS topic | yes | context/finadvisor/epic/E8-observability/tickets/E8-T4-four-alarms-and-slos.md |
| E8-T5 | 430 | Langfuse unit counter and sampler for the Hobby budget | Langfuse unit counter and sampler for the Hobby budget | yes | context/finadvisor/epic/E8-observability/tickets/E8-T5-langfuse-unit-counter-and-sampler.md |
| E8-T6 | 431 | Spend ledger export and preflight check at env-down | Spend ledger export and preflight check at env-down | yes | context/finadvisor/epic/E8-observability/tickets/E8-T6-spend-ledger-export-at-env-down.md |
| E8-T7 | 432 | readyz v3 checks: RLS, pgvector, keys, verifier, JWKS | readyz v3 checks: RLS, pgvector, keys, verifier, JWKS | yes | context/finadvisor/epic/E8-observability/tickets/E8-T7-readyz-v3-checks.md |
| E8-T9 | - | - | Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling | yes | context/finadvisor/epic/E8-observability/tickets/E8-T9-prod-alarms-and-langfuse-sampling.md |
| - | - | - | - | yes | context/finadvisor/epic/README.md |
| - | - | - | - | yes | context/finadvisor/epic/plan.md |

## New tickets (no issue yet)

- E2-T13: Add Valkey to compose and CI, and move the answer cache to it (size M, depends on -; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T13-valkey-and-answer-cache-move.md)
- E2-T14: Limit requests per user and tenant in the api (size S, depends on E2-T4, E2-T13; context/finadvisor/epic/E2-llm-gateway/tickets/E2-T14-api-request-limits.md)
- E4-T12: Replay erasures from S3 after a database restore (size S, depends on E4-T10; context/finadvisor/epic/E4-data-platform/tickets/E4-T12-erasure-replay-after-restore.md)
- E4-T13: Delete old messages and published outbox rows in batches (size S, depends on E4-T7; context/finadvisor/epic/E4-data-platform/tickets/E4-T13-retention-batch-delete.md)
- E7-T16: Create the prod AWS account stack and block destroy tools (size M, depends on E7-T4, E7-T9; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T16-prod-account-stack.md)
- E7-T17: Terraform prod data: RDS Multi-AZ with backups and ElastiCache Valkey (size M, depends on E7-T5, E7-T16; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T17-terraform-prod-data.md)
- E7-T18: Terraform prod app: tasks in 2 zones, autoscaling, scheduled floor (size M, depends on E7-T6, E7-T17; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T18-terraform-prod-app.md)
- E7-T19: Prod edge: own domain, HTTPS to the origin and a WAF rate rule (size S, depends on E7-T7, E7-T18; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T19-prod-edge-https.md)
- E7-T20: Add the deploy-prod workflow with approval and alarm rollback (size M, depends on E7-T14, E7-T18, E8-T4, E8-T9; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T20-deploy-prod-workflow.md)
- E7-T21: Add the restore drill: point-in-time restore and erasure replay (size M, depends on E7-T17, E7-T18, E4-T12; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T21-restore-drill.md)
- E7-T22: Load test prod with a stub OpenAI, a task kill and a Valkey failover (size M, depends on E7-T19, E7-T20, E2-T5, E2-T6, E2-T14; context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T22-load-test.md)
- E8-T9: Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling (size M, depends on E8-T4, E8-T5, E7-T18; context/finadvisor/epic/E8-observability/tickets/E8-T9-prod-alarms-and-langfuse-sampling.md)

## depends_on changes

- E2-T4: ['E2-T2', 'E2-T12'] -> ['E2-T2', 'E2-T12', 'E2-T13']
- E4-T10: ['E4-T9', 'E1-T3', 'E7-T5'] -> ['E4-T9', 'E1-T3', 'E7-T5', 'E4-T7']
- E4-T11: ['E1-T3'] -> ['E1-T3', 'E2-T6']
- E4-T7: ['E4-T3'] -> ['E4-T3', 'E2-T4', 'E2-T13']
- E5-T12: ['E5-T9', 'E4-T7'] -> ['E5-T9', 'E4-T7', 'E2-T6']
