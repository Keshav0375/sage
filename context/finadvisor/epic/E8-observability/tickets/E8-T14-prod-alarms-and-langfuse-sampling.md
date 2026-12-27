---
key: "E8-T14"
title: "Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T12", "E8-T3", "E8-T4", "E8-T5", "E8-T11", "E8-T13"]
arch_refs: ["deep-dive/09-observability.md#92-metrics-and-logs", "deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "deep-dive/09-observability.md#94-alarms-and-slos", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests", "decision-logs.md#adr-072-three-services-and-scaling-on-open-streams"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the 14 prod alarms, the OpenAI tier-cap alarm included, and set Langfuse Core sampling for each load step.

## Description
For: prod profile. The demo works without this ticket: with `profile = demo` the plan stays at the 4 alarms of E8-T4 and Langfuse Hobby.

Implements 9.4: "Prod: 14 alarms, one person on call (D49, ADR-066, ADR-072)", and 9.3: "**Prod** uses Langfuse Core ($29/month plus overage). SDK and Kong plugin sample by the same hash of the trace id: 10% at L1, 10% at L2, 2% at L3 (ESTIMATE, 12 units a question)."

**Alarms** (new `terraform/app/alarms_prod.tf`, only when `profile = prod`). It creates all 14; `alarms.tf` of E8-T4 creates nothing in prod. Action of each: the SNS alarm topic of the prod `bootstrap` stack (E8-T9), read by data source. ALB, target group, RDS and Valkey ids come from `core` outputs. Thresholds and periods are variables; 9.4 gives them to this ticket (ESTIMATE).

| Alarm | Source and condition |
|---|---|
| `fa-api-5xx` | public ALB target 5xx rate > 1% for 5 min |
| `fa-healthy-tasks` | `api` target group healthy hosts < 2 |
| `fa-ttft-p95` | `chat_ttft_ms` p95 > 3500 for 15 min |
| `fa-429-rate` | metric math `100 * SUM(openai_429_total) / (3 * SAMPLE_COUNT(chat_total_ms))` > 1 for 15 min (3 = embed, rerank and answer for each turn, ASSUMPTION) |
| `fa-breaker-open` | maximum of `openai_shed_level` >= 4 in 5 min (4 = a breaker is open, E8-T3) |
| `fa-tenant-budget` | `budget_used_ratio` >= 0.8 |
| `fa-openai-tier-cap` | `llm_spend_mtd_usd` >= 0.7 x `openai_tier_cap_usd` (5000 at L1, 200000 at L2 and L3, ASSUMPTION) |
| `fa-rds-cpu` | RDS CPU > 80% for 15 min |
| `fa-rds-storage` | free storage < 20% of allocated |
| `fa-rds-connections` | connections > 60% of `max_connections` |
| `fa-valkey` | `Evictions` > 0 or `valkey_errors_total` > 0 for 5 min (one metric-math alarm) |
| `fa-outbox-lag` | `outbox_oldest_age_s` > 300 for 10 min |
| `fa-kong-healthy` | `kong` target group healthy hosts < 2 |
| `fa-llm-errors` | internal ALB: `HTTPCode_Target_5XX_Count` of the `kong` target group + `HTTPCode_ELB_5XX`, > 5 in 5 min |

The demo alarm `fa-llm-spend` does not exist in prod; the tier-cap alarm replaces it. No log metric filter: it would add a metric.

**Sampling.** Variable `load_step` sets `LANGFUSE_TRACE_SAMPLE_RATE` (E8-T5) to 0.10, 0.10, 0.02 on `api` and `worker`, with `APP_PROFILE=prod`. The plugin follows the sample flag header of the api. The prod Langfuse keys are those of the Core project. `LANGFUSE_UNIT_CAP=5000000` (ASSUMPTION: the demo cap would stop sending; Core bills overage).

**Daily schema check** (prod only, in `terraform/jobs/`): an EventBridge schedule runs `jobs schema-check` (E7-T12) daily with the run role from `core` (E8-T11) and the schema image. An EventBridge rule on ECS task STOPPED with a non-zero exit code of that family sends to the SNS topic of the prod `bootstrap` stack (ASSUMPTION on the mechanism).

**Failure behaviour.** An alarm only notifies (rollback: E8-T16). Missing data is `notBreaching`, except `fa-outbox-lag` (a dead worker sends no outbox age), `fa-healthy-tasks` and `fa-kong-healthy`, which are `breaching`. A Langfuse failure never affects a request.

Out of scope: alarm rollback in ECS (E8-T16), metric emission (E8-T3, E8-T4), log retention, the SNS email confirmation (manual, 16.4).

## Acceptance criteria
- [ ] Given `profile = prod`, when `terraform test` runs `terraform/app/tests/alarms_prod.tftest.hcl` (mocked AWS provider), then there are exactly 14 `aws_cloudwatch_metric_alarm` resources with the names above, each with the SNS topic as action and the missing-data rule above.
- [ ] Given `profile = demo`, then the same test finds exactly the 4 alarms of E8-T4.
- [ ] Given `profile = prod`, then the expressions of `fa-429-rate`, `fa-valkey` and `fa-llm-errors` and the thresholds of all 14 match the table (`alarms_prod.tftest.hcl`).
- [ ] Given `load_step` L1, L2, L3, then the sample rate is 0.10, 0.10, 0.02 and the tier-cap threshold is 3500, 140000, 140000, and `api` and `worker` have `APP_PROFILE=prod` and `LANGFUSE_UNIT_CAP=5000000` (`alarms_prod.tftest.hcl`).
- [ ] Given the code and the prod plan, then the custom names of namespace `FinAdvisor` are the 15 of 9.2, the alarms use only these names, and there is no `aws_cloudwatch_log_metric_filter` (`tests/infra/test_alarms.py::test_prod_metric_names`).
- [ ] Given `terraform validate` on the `app` stack, then exit 0.
- [ ] Given the `jobs` plan JSON, then prod has one daily schedule with its target and run role, and the failure rule with the SNS target; demo has none (`tests/infra/test_jobs_prod_plan.py::test_schema_check_schedule`).

The real checks run in E8-T18.
