---
key: "E8-T14"
title: "Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T4", "E8-T5", "E8-T13"]
arch_refs: ["deep-dive/09-observability.md#92-metrics-and-logs", "deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "deep-dive/09-observability.md#94-alarms-and-slos", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the 12 prod alarms, including the OpenAI tier-cap alarm, and set Langfuse Core sampling for each load step.

## Description
For: prod profile. The demo works without this ticket: with `profile = demo` the plan stays at the 4 alarms of E8-T4 and Langfuse Hobby.

Implements 9.4: "Prod: 12 alarms, one person on call (D49, ADR-066)", and 9.3: "**Prod** uses Langfuse Core ($29/month plus overage). SDK and Kong plugin sample by the same hash of the trace id: 10% at L1, 10% at L2, 2% at L3 (ESTIMATE, 12 units a question)."

**Alarms** (new `terraform/app/alarms_prod.tf`, only when `profile = prod`). This file creates all 12, `fa-api-5xx` and `fa-ttft-p95` included (E8-T16 rolls back on these two); `alarms.tf` of E8-T4 creates nothing in prod. Action of each: variable `alarm_topic_arn` (ASSUMPTION: an SNS email topic of the prod account). Thresholds are variables. Those not set by the arch are ASSUMPTION.

| Alarm | Source and condition |
|---|---|
| `fa-api-5xx` | ALB target 5xx rate > 1% for 5 min (ASSUMPTION) |
| `fa-healthy-tasks` | ALB healthy host count < 2 (ASSUMPTION) |
| `fa-ttft-p95` | `chat_ttft_ms` p95 > 3500 for 15 min |
| `fa-429-rate` | 1% of calls: metric math `100 * SUM(openai_429_total) / (3 * SAMPLE_COUNT(chat_total_ms))` > 1 for 15 min (stats `Sum` and `SampleCount`). 3 = embed, rerank and answer for each turn (ASSUMPTION; cache hits make the true number of calls lower). No turns = no alarm |
| `fa-breaker-open` | maximum of `openai_shed_level` >= 4 in 5 min (4 = a breaker is open, E8-T3). No log metric filter: it would be a 15th metric |
| `fa-tenant-budget` | `budget_used_ratio` >= 0.8 |
| `fa-openai-tier-cap` | `llm_spend_mtd_usd` >= 0.7 x `openai_tier_cap_usd` (5000 at L1, 200000 at L2 and L3) |
| `fa-rds-cpu` | RDS CPU > 80% for 15 min (ASSUMPTION) |
| `fa-rds-storage` | free storage < 20% of allocated (ASSUMPTION) |
| `fa-rds-connections` | connections > 60% of `max_connections` |
| `fa-valkey` | ElastiCache `Evictions` > 0 or `valkey_errors_total` > 0 for 5 min (one metric-math alarm) |
| `fa-outbox-lag` | `outbox_oldest_age_s` > 300 for 10 min |

The demo alarm `fa-llm-spend` (20 USD) is not created in prod; the tier-cap alarm replaces it. `llm_spend_mtd_usd` is the SUM of `tenant_budget.used_usd` (E8-T4).

**Sampling.** Variable `load_step` (`L1`, `L2`, `L3`) sets `LANGFUSE_TRACE_SAMPLE_RATE` (E8-T5) to 0.10, 0.10, 0.02 on `api` and `worker`, and `APP_PROFILE=prod`. The prod Langfuse keys are those of the Core project. `LANGFUSE_UNIT_CAP=5000000` (ASSUMPTION: the demo value 50000 would stop sending; Core bills overage).

**Failure behaviour.** An alarm only notifies. Missing data is `notBreaching`, except `fa-healthy-tasks`, which is `breaching`. Langfuse or export failure never affects a request.

**Check without AWS.** `terraform validate`, and `terraform test` with a mocked AWS provider (new `terraform/app/tests/alarms_prod.tftest.hcl`).

Out of scope: the prod stacks (E8-T9, E8-T11, E8-T13), alarm rollback in `deploy-prod` (E8-T16), log retention, the metric emission (E8-T3, E8-T4).

## Acceptance criteria
- [ ] Given `profile = prod`, when `terraform test` runs `alarms_prod.tftest.hcl`, then there are exactly 12 `aws_cloudwatch_metric_alarm` resources with the names above, each with `alarm_actions` = `alarm_topic_arn`.
- [ ] Given `profile = demo`, then the same test finds exactly the 4 alarms of E8-T4 and no prod alarm.
- [ ] Given `profile = prod`, then `fa-429-rate` has the expression above over `openai_429_total` (`Sum`) and `chat_total_ms` (`SampleCount`), threshold `> 1` over 15 min and missing data `notBreaching`; `fa-breaker-open` is `Maximum` of `openai_shed_level` >= 4 over 5 min (`alarms_prod.tftest.hcl`).
- [ ] Given `load_step = L1`, `L2`, `L3`, then the sample rate is 0.10, 0.10, 0.02 and the tier-cap threshold is 3500, 140000, 140000 (`alarms_prod.tftest.hcl`).
- [ ] Given the metric names used by the alarms and the app, then the custom names of namespace `FinAdvisor` are exactly the 14 of E8-T3, and the prod plan has no `aws_cloudwatch_log_metric_filter` (`tests/infra/test_alarms.py::test_prod_metric_names`).
- [ ] Given a `terraform validate` of the `app` stack, then exit 0.
- [ ] Given a built prod env, when `aws cloudwatch set-alarm-state` forces `fa-openai-tier-cap` to ALARM, then the subscriber gets one message (manual, noted in the PR).
