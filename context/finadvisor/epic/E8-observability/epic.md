---
key: "E8"
title: "Observability and production"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0", "E1", "E2", "E3", "E4", "E5", "E6", "E7"]
arch_refs: ["deep-dive/09-observability.md#91-tracing", "deep-dive/09-observability.md#92-metrics-and-logs", "deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "deep-dive/09-observability.md#94-alarms-and-slos", "deep-dive/09-observability.md#95-spend-control", "deep-dive/09-observability.md#96-health", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "decision-logs.md#adr-062-budget-per-tenant-with-reservations", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-069-kubernetes-manifests-outside-the-release-path", "decision-logs.md#adr-073-images-are-built-once-promoted-by-digest-and-signed", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":360,"id":7043432986,"node_id":"I_kwDOSfd6OM8AAAABo9JCGg","url":"https://github.com/Keshav0375/FinAdvisor/issues/360"}
updated: "2026-12-27"
---
## Goal
Lane L-OBS: learn how production LLM observability fits inside free tiers, then build the code of the prod profile. Observability: JSON logs with a trace id and redaction, OpenTelemetry to X-Ray (OTLP with SigV4), CloudWatch EMF metrics (10 names in demo, 15 in prod), one dashboard, alarms to one SNS topic (4 in demo, 14 in prod), a Langfuse unit counter and sampler, the spend ledger export that lets month-to-date survive env-down, and the `/readyz` checks. Production (ADR-059): prod is always on, in its own AWS account, changed by approved workflows; images are built once, promoted by digest and signed. E8 writes code and proves it with unit, integration, plan and workflow tests; the last epic, E9, runs it (demo first, then the paid prod runs). The last ticket adds Kubernetes manifests outside the release path.

## Scope
Tickets, in build order. All are code with tests; none needs a deployed environment, except the spike E8-T1 (sandbox account). Live and prod runs are in E9.
- E8-T1 Spike S-O1: OTLP with SigV4 to X-Ray from Python
- E8-T2 OTel tracing to X-Ray with ADOT then logs-only fallback
- E8-T3 EMF metrics (15 names, 10 in demo) and one dashboard
- E8-T4 Four CloudWatch alarms and SLO checks to the SNS topic
- E8-T5 Langfuse unit counter and sampler for the Hobby budget
- E8-T6 Spend ledger export and preflight check at env-down
- E8-T7 readyz v3 checks: RLS, pgvector, keys, verifier, JWKS

Production code (the runs are in E9-T7 to E9-T11):
- E8-T8 Replay erasures from S3 after a database restore
- E8-T9 Create the prod AWS account stack, roles and image repos
- E8-T10 Add the prod destroy guard and drift check
- E8-T11 Terraform dns-prod: zone and certificates
- E8-T12 Terraform prod core: network, RDS Multi-AZ and Valkey
- E8-T13 Terraform prod core: secrets, roles, jobs and the schema-check schedule
- E8-T14 Add the infra-prod workflow with approval
- E8-T15 Terraform prod app: three services in 2 zones with autoscaling
- E8-T16 Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling
- E8-T17 Promote images to prod: copy by digest, compare, sign, verify
- E8-T18 Add deploy-prod: approval, gate check, alarm rollback, smoke
- E8-T19 Add the weekly-digest job: rescan images, check that digests exist
- E8-T20 Add the ops-prod workflow with tenant, user and ingest jobs
- E8-T21 Prod cutover code: app domain, Cognito callback and edge test script
- E8-T22 Add the prod restore action: restore, replay, switch
- E8-T23 Sync Langfuse datasets, score configs and model prices from git
- E8-T24 Add the stub OpenAI and the load test script

Kubernetes (last):
- E8-T25 Add the kustomize base and the kind CI job

Out of scope: the Langfuse SDK wrapper itself (E0-T8), the gateway ledger and tenant budgets (E2-T7, E2-T13), the `langfuse-tracer` Kong plugin (E2-T15), Terraform of the demo stacks and the bootstrap SNS topic (E7), the online judge (E5), AWS Budgets definitions (E7 bootstrap), real clients, a second region.

## ADRs
ADR-051 (observability and spend control on AWS), amended by ADR-054 (model generations come from the Kong plugin `langfuse-tracer`), ADR-062 (budget per tenant) and ADR-066 (prod delivery, alarms and load tests). Production: ADR-059 (demo and prod), ADR-064 (request limits, HTTPS origin), ADR-065 (recovery), ADR-072 (three services), ADR-073 (images), ADR-074 (rollback and deploy order), ADR-077 (everything as code). Kubernetes: ADR-069.

## Exit criteria
In E8 (CI, no deployed environment):
- All E8 tickets are closed with their tests green, and the CI coverage gate passes.
- One turn in the tests has the span names of 9.1.1, and the same trace id in the log line, the Langfuse pipeline trace and the `langfuse-tracer` generation (compose Kong, stubs); the `api` SDK sends no generation.
- The tests show: demo has at most 10 EMF metric names and exactly 4 alarms; prod has 15 custom metric names and 14 alarms.
- Preflight fails with a ledger fixture of 20 USD; the unit counter and month-to-date survive an export and import into an empty DB.
- Script and workflow tests show that `env-down`, `sweep` and the reapers refuse the prod account id, and that `deploy-prod` needs approval.
- `fa-llm-spend` has threshold 20 (E8-T4).

On a live environment (checked in E9):
- A smoke request shows one Langfuse trace with generation usage from `langfuse-tracer` (one generation per `/llm/*` call, none from the `api` SDK), one X-Ray trace with the span names of 9.1.1 (or the documented fallback), and the same trace id in the log line: E9-T3.
- Demo: at most 10 EMF metric names; exactly 4 alarms and 2 Budgets after `env-up`: E9-T3. None remain after `env-down` + `sweep`, except the Budgets and the bootstrap SNS topic: E9-T2.
- A tenant at its budget gets passages only, other tenants are not affected: E9-T3 AC14. `fa-llm-spend` reaches the SNS subscriber (forced state): E9-T3. The unit counter persists across an env-down/up cycle: E9-T3 AC13.
- Logs contain no prompt, question or answer text (grep on the smoke run): E9-T3.
- A forced bad image rolls back with `deploy-demo`: E9-T5.
- Prod: the first deploy, with `deploy-prod` approval: E9-T7. The metric names and alarms on prod, and the refusal of the prod account id: E9-T7. The restore drill: E9-T9. The load test: E9-T10. The rollback drill: E9-T11. All three pass before launch.
