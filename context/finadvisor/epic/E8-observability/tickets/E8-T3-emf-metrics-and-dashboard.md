---
key: "E8-T3"
title: "EMF metrics (max 10 names) and one dashboard"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T8", "E7-T6"]
arch_refs: ["deep-dive/09-observability.md#92-metrics-and-logs", "deep-dive/09-observability.md#94-alarms-and-slos", "deep-dive/09-observability.md#98-free-tier-limits-watch-list", "decision-logs.md#adr-051-observability-and-spend-control-on-aws"]
issue: {"repo":"Keshav0375/FinAdvisor","number":428,"id":7043506337,"node_id":"I_kwDOSfd6OM8AAAABo9NgoQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/428"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Emit the 10 CloudWatch EMF metrics from the app and create one per-env dashboard with Terraform.

## Description
Why: "CloudWatch Embedded Metric Format, at most 10 metric names (alarms and dimensions multiply cost; proposed set, ASSUMPTION on names)" (9.2). "Everything else ... is a structured log event ... not a CloudWatch metric."

Build:
1. `backend/src/observability/metrics.py`: `emit(name, value, unit)` writes an EMF JSON line to stdout (namespace `FinAdvisor`, dimension `env_id` only). A fixed enum of exactly these names; any other name raises: `chat_ttft_ms`, `chat_total_ms`, `retrieval_stage_ms`, `rerank_ms`, `degraded_total`, `refusal_total`, `verifier_fail_total`, `llm_spend_mtd_usd` (gauge, emitted after each ledger append), `answer_cache_hit_ratio`, `outbox_oldest_age_s` (worker). Write failure logs one line and never affects the request (9.9).
2. Call sites that exist at merge time (chat stream timings, degraded and refusal events); the ledger and gate lanes call `emit` later.
3. Terraform `terraform/app/dashboard.tf` (E7 `app` stack): one `aws_cloudwatch_dashboard` named `fa-<env_id>` with widgets for chat latency (ttft, total), degrade and refusal, cost (`llm_spend_mtd_usd`), outbox. It is destroyed with the env.

Out of scope: alarms (E8-T4), log groups (E7), the ledger append itself (E2-T3).

## Acceptance criteria
- [ ] Given `emit("chat_ttft_ms", 1200, "Milliseconds")`, then stdout holds one valid EMF object with `_aws.CloudWatchMetrics`, namespace `FinAdvisor`, dimension `env_id` (`backend/tests/observability/test_metrics.py::test_emf_shape`).
- [ ] Given any name outside the ten, then `emit` raises; and the enum has exactly 10 members (`test_metrics.py::test_name_set_is_ten`).
- [ ] Given stdout is closed, when `emit` is called, then no exception propagates (`test_metrics.py::test_write_failure_isolated`).
- [ ] Given `terraform validate` and `terraform plan` on the `app` stack, then the plan creates exactly one `aws_cloudwatch_dashboard` and no `aws_cloudwatch_metric_alarm` (`terraform plan -json | jq` count check in CI).
- [ ] Given a built env after a smoke chat, when `aws cloudwatch list-metrics --namespace FinAdvisor` runs, then at most 10 distinct metric names are listed.
