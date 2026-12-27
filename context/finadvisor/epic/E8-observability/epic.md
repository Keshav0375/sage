---
key: "E8"
title: "Observability and production"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0", "E1", "E2", "E4", "E7"]
arch_refs: ["deep-dive/09-observability.md#91-tracing", "deep-dive/09-observability.md#92-metrics-and-logs", "deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "deep-dive/09-observability.md#94-alarms-and-slos", "deep-dive/09-observability.md#95-spend-control", "deep-dive/09-observability.md#96-health", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "decision-logs.md#adr-062-budget-per-tenant-with-reservations", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-069-kubernetes-manifests-outside-the-release-path"]
issue: {"repo":"Keshav0375/FinAdvisor","number":360,"id":7043432986,"node_id":"I_kwDOSfd6OM8AAAABo9JCGg","url":"https://github.com/Keshav0375/FinAdvisor/issues/360"}
updated: "2026-12-27"
---
## Goal
Lane L-OBS: learn how production LLM observability fits inside free tiers, then run the prod profile. Observability: JSON logs with a trace id and redaction, OpenTelemetry to X-Ray (OTLP with SigV4), at most 10 CloudWatch EMF metrics in demo (14 in prod), one dashboard, 4 alarms to one SNS topic in demo (12 in prod), a Langfuse Hobby unit counter and sampler, the spend ledger export that lets month-to-date survive env-down, and the v3 `/readyz` checks. Production (ADR-059): prod is always on, in its own AWS account, changed by an approved deploy; prod work does not block the demo. The last ticket adds Kubernetes manifests outside the release path.

## Scope
Tickets (see plan.md section 3):
- E8-T1 spike S-O1 (OTLP with SigV4 to X-Ray from Python)
- E8-T2 OTel tracing to X-Ray (fallback ADOT, then logs-only)
- E8-T3 EMF metrics (10 in demo, 14 in prod) and one dashboard
- E8-T4 four demo alarms, the 60 s spend gauge and SLOs to the SNS topic
- E8-T5 Langfuse unit counter and sampler, sampling by hash of the trace id
- E8-T6 spend ledger export at env-down
- E8-T7 `/readyz` v3 checks (ignores Valkey; red during an erasure replay)

Production (after the phase 1 to 4 gates; the demo works without them):
- E8-T8 replay erasures from S3 after a database restore
- E8-T9 prod account stack and blocked destroy tools
- E8-T10 `terraform/dns-prod`: zone and certificates
- E8-T11 prod data: RDS Multi-AZ with backups, ElastiCache for Valkey
- E8-T12 `infra-prod` workflow with approval
- E8-T13 prod app: tasks in 2 zones, autoscaling, scheduled floor
- E8-T14 prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling
- E8-T15 promote images to prod: copy by digest, compare, sign, verify
- E8-T16 `deploy-prod` with approval and alarm rollback
- E8-T17 `weekly-digest` job
- E8-T18 `ops-prod`: first prod tenants, users and corpus
- E8-T19 prod edge: own domain, HTTPS origin, WAF rate rule
- E8-T20 restore drill
- E8-T21 Langfuse datasets, score configs and model prices from git
- E8-T22 load test with a stub OpenAI

Kubernetes (last):
- E8-T23 kustomize base and `kind` CI job

Out of scope: the Langfuse SDK wrapper itself (E0-T8), the gateway ledger and tenant budgets (E2-T5, E2-T11), the `langfuse-tracer` Kong plugin (E2-T13), Terraform of the demo stacks and the bootstrap SNS topic (E7), the online judge (E5), AWS Budgets definitions (E7 bootstrap), real clients, a second region.

## ADRs
ADR-051 (observability and spend control on AWS; supersedes the GCP parts of ADR-018), amended by ADR-054 (model generations come from the Kong plugin `langfuse-tracer`), ADR-062 (budget per tenant) and ADR-066 (prod delivery, alarms and load tests). Production: ADR-059 (demo and prod), ADR-064 (request limits, HTTPS origin), ADR-065 (recovery). Kubernetes: ADR-069.

## Exit criteria
From 9.10:
- A smoke request shows one Langfuse trace with generation usage from `langfuse-tracer` (one generation per `/llm/*` call, none from the `api` SDK), one X-Ray trace with the span names of 9.1.1 (or the documented fallback), and the same trace id in the log line.
- Demo: at most 10 EMF metric names; exactly 4 alarms after `env-up`; none remain after `env-down` + `sweep`, except Budgets and the bootstrap SNS topic.
- A tenant at its budget gets passages only, other tenants are not affected; `fa-llm-spend` fires at 20 USD; preflight fails with a ledger fixture of 20 USD.
- Prod: 14 custom metric names and 12 alarms exist (E8-T14).
- Prod (14.10): `env-down`, `sweep` and the reapers refuse the prod account id; `deploy-prod` needs approval and a forced bad image rolls back; the load test and the restore drill pass before launch.
- Logs contain no prompt, question or answer text (grep test on the smoke run).
- The unit counter persists across an env-down/up cycle.

## Re-plan 2026-12-20 (pruned master)
- E8-T2: the new OTel code goes in `observability/otel.py` (`init_otel`) because the kept `observability/tracing.py` is the Langfuse wrapper; tests in `test_otel.py`.
- E8-T3, E8-T4: Terraform path corrected to `terraform/app/` (was `infra/terraform/app/`).
- E8-T7: extends the kept `api/probes.py` (the old `api/health.py` is deleted) and keeps its `{"status","checks":{name:"ok"|"fail"}}` shape and `ReadinessCache`; depends_on adds E1-T4, E1-T5.
- E7-T14: builds on the kept `observability/logging.py`, `tracing.user_hash` and `pii.fallback.RegexRedactor` (no duplicate module); adds `ENV_ID` and `LOG_MAX_FIELD_CHARS` to Settings; status reset from blocked to todo, stale v2 branch cleared; tests extend the kept `backend/tests/test_logging.py`.
- No ticket grew in size.
