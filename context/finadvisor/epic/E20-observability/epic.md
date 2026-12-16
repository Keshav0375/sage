---
key: "E20"
title: "Observability and spend control"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0"]
arch_refs: ["deep-dive/09-observability.md#91-tracing", "deep-dive/09-observability.md#92-metrics-and-logs", "deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "deep-dive/09-observability.md#94-alarms-and-slos", "deep-dive/09-observability.md#95-spend-control", "deep-dive/09-observability.md#96-health", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "decision-logs.md#adr-051"]
issue: {"repo":"Keshav0375/FinAdvisor","number":360,"id":7043432986,"node_id":"I_kwDOSfd6OM8AAAABo9JCGg","url":"https://github.com/Keshav0375/FinAdvisor/issues/360"}
updated: "2026-12-15"
---
## Goal
Lane L-OBS: learn how production LLM observability fits inside free tiers. JSON logs with a trace id and redaction, OpenTelemetry to X-Ray (OTLP with SigV4), at most 10 CloudWatch EMF metrics, one dashboard, 4 alarms to one SNS topic, a Langfuse Hobby unit counter and sampler, the spend ledger export that lets month-to-date survive env-down, and the v3 `/readyz` checks.

## Scope
Tickets (see plan.md section 3):
- E9-T1 structured JSON logging with redaction (moved from v2, blocked, kept)
- E20-T1 spike S-O1 (OTLP with SigV4 to X-Ray from Python)
- E20-T2 OTel tracing to X-Ray (fallback ADOT, then logs-only)
- E20-T3 EMF metrics (<= 10) and one dashboard
- E20-T4 four alarms and SLOs to the SNS topic
- E20-T5 Langfuse unit counter and sampler
- E20-T6 spend ledger export at env-down
- E20-T7 `/readyz` v3 checks

Out of scope: the Langfuse SDK wrapper itself (E0-T8), the gateway ledger and budget guard (E15-T3, E15-T6), Terraform for the ECS service, ALB and bootstrap SNS topic (E14), the online judge (E18), AWS Budgets definitions (E14 bootstrap).

## ADRs
ADR-051 (observability and spend control on AWS; supersedes the GCP parts of ADR-018).

## Exit criteria
From 9.10:
- A smoke request shows one Langfuse trace with generation usage, one X-Ray trace with the span names of 9.1.1 (or the documented fallback), and the same trace id in the log line.
- At most 10 EMF metric names; exactly 4 alarms after `env-up`; none remain after `env-down` + `sweep`, except Budgets and the bootstrap SNS topic.
- Ledger at 25 USD makes the next request retrieval-only; preflight fails with a ledger fixture of 20 USD.
- Logs contain no prompt, question or answer text (grep test on the smoke run).
- The unit counter persists across an env-down/up cycle.
