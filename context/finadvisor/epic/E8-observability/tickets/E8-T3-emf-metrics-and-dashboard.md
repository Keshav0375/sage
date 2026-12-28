---
key: "E8-T3"
title: "EMF metrics (15 names, 10 in demo) and one dashboard"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T11", "E7-T18", "E7-T11"]
arch_refs: ["deep-dive/09-observability.md#92-metrics-and-logs", "deep-dive/09-observability.md#94-alarms-and-slos", "deep-dive/09-observability.md#98-free-tier-limits-watch-list", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests"]
issue: {"repo":"Keshav0375/FinAdvisor","number":428,"id":7043506337,"node_id":"I_kwDOSfd6OM8AAAABo9NgoQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/428"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Emit the 10 CloudWatch EMF metrics of the demo, plus 5 more in prod, from the app and create one per-env dashboard with Terraform.

## Description
Why: "CloudWatch Embedded Metric Format (alarms and dimensions multiply cost; proposed set, ASSUMPTION on names). Demo: at most 10 names, the first table. Prod: 15 custom metrics (D49, ADR-066, ADR-072)" (9.2). "Everything else ... is a structured log event ... not a CloudWatch metric."

Build:
1. `backend/src/observability/metrics.py`: `emit(name, value, unit)` writes an EMF JSON line to stdout (namespace `FinAdvisor`, dimension `env_id` only). A fixed enum of exactly 15 names; any other name raises. The 10 names of both profiles: `chat_ttft_ms`, `chat_total_ms`, `retrieval_stage_ms`, `rerank_ms`, `degraded_total`, `refusal_total`, `verifier_fail_total`, `llm_spend_mtd_usd` (gauge: month-to-date SUM of `tenant_budget.used_usd`, open reservations included; the worker emits it every 60 s, the loop is built in E8-T4), `answer_cache_hit_ratio`, `outbox_oldest_age_s` (worker). The 5 prod names: `open_streams` (open SSE streams; item 1a), `valkey_errors_total` (Valkey client, E2-T10), `openai_shed_level` and `openai_429_total` (`llm_gateway`, E2-T12; `openai_shed_level` values are below), `budget_used_ratio` (`used_usd` / `monthly_budget_usd`; ASSUMPTION: the highest value of all tenants, because the only dimension is `env_id`; emitted by the E8-T4 worker loop). The existing setting `ENV_PROFILE` (`dev`, `demo`, `prod`; E0-T3) decides; add no second setting. In `dev` and `demo`, `emit` drops the 5 prod names without an error. Write failure logs one line and never affects the request (9.9).
`openai_shed_level` values (ASSUMPTION: the arch names no numbers): 0 normal, 1 luna low, 2 terra short, 3 luna refused, 4 a breaker is open. The highest that applies is emitted at each change.
1a. `open_streams`: "open SSE streams; each uvicorn process emits its own count with CloudWatch EMF, one value a minute; scaling signal of `api`" (9.2). Count up when an SSE stream (chat or resume) opens, down when it ends, also on error or client disconnect. A task in each process emits the count every 60 s, also when it is 0. The E8-T15 autoscaling reads it.
2. Call sites that exist at merge time (chat stream timings, degraded and refusal events, Valkey errors, shed level and 429s); the other lanes call `emit` later.
3. Terraform `terraform/app/dashboard.tf` (E7 `app` stack): one `aws_cloudwatch_dashboard` named `fa-<env_id>` with widgets for chat latency (ttft, total), degrade and refusal, cost (`llm_spend_mtd_usd`), outbox, Kong (ASSUMPTION: AWS/ApplicationELB healthy hosts and 5xx of the `kong` target group); in prod also `open_streams`, Valkey errors, shed level, 429s and budget use. In both profiles one log widget (the saved log query of 17.12) on the log group `/fa/<env_id>/api` (E7-T7): `filter event = "client_event" | sort @timestamp desc | limit 50` (E3-T11 writes these lines; the widget form is an ASSUMPTION). It is destroyed with the env.

Out of scope: alarms (E8-T4), log groups (E7), the ledger append itself (E2-T7).

Live run: E9-T3.

## Tests
- Unit: `backend/tests/observability/test_metrics.py`
- Integration: `backend/tests/integration/test_metrics_valkey.py`
- Plan / workflow: `tests/infra/test_dashboard.py`

## Acceptance criteria
- [ ] Given `emit("chat_ttft_ms", 1200, "Milliseconds")`, then stdout holds one valid EMF object with `_aws.CloudWatchMetrics`, namespace `FinAdvisor`, dimension `env_id` (`backend/tests/observability/test_metrics.py::test_emf_shape`).
- [ ] Given any name outside the set, then `emit` raises; and the enum has exactly 15 members (`test_metrics.py::test_name_set_is_fifteen`).
- [ ] Given `ENV_PROFILE=demo` or `dev`, then the 5 prod names write nothing; given `prod`, each writes one EMF object (`test_metrics.py::test_prod_names_by_profile`).
- [ ] Given a stub Valkey that raises, a 429 from a stub Kong and a shed level change, when the call sites run with `prod`, then `valkey_errors_total`, `openai_429_total` and `openai_shed_level` are emitted (`backend/tests/observability/test_metrics.py::test_call_sites`).
- [ ] Given `prod`, when a breaker opens, then `openai_shed_level` is emitted with value 4, also if a lower level applies at the same time (`test_metrics.py::test_breaker_open_emits_4`).
- [ ] Given `prod`, a fake clock and 2 open SSE streams, then `open_streams` = 2 is emitted each 60 s; after one ends and one client disconnects it is 0 (`backend/tests/observability/test_metrics.py::test_open_streams`).
- [ ] Given stdout is closed, when `emit` is called, then no exception propagates (`test_metrics.py::test_write_failure_isolated`).
- [ ] Given `terraform validate` and the `app` plan JSON, then the plan creates exactly one `aws_cloudwatch_dashboard` and `dashboard.tf` holds no alarm resource (`tests/infra/test_dashboard.py::test_one_dashboard`).
- [ ] Given the `app` plan JSON with `profile=demo` and `prod`, then the dashboard body has one `log` widget whose query reads `/fa/<env_id>/api` and filters `client_event` (`tests/infra/test_dashboard.py::test_client_events_query`).
- [ ] Given `ENV_PROFILE=demo`, when every one of the 15 names is emitted and the stdout EMF lines are read, then at most 10 distinct metric names appear, all in namespace `FinAdvisor` with only the dimension `env_id` (`backend/tests/observability/test_metrics.py::test_demo_at_most_ten`).
- [ ] Given a Valkey client that points to a closed port, when a call site runs with `prod`, then `valkey_errors_total` is emitted and the call does not raise; with the compose Valkey up, nothing is emitted (`backend/tests/integration/test_metrics_valkey.py::test_valkey_errors_counted`).
