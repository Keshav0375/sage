---
key: "E8-T4"
title: "Four CloudWatch alarms and SLO checks to the SNS topic"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T3"]
arch_refs: ["deep-dive/09-observability.md#94-alarms-and-slos", "deep-dive/09-observability.md#97-what-survives-destroy", "deep-dive/09-observability.md#910-done-checks", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "deep-dive/09-observability.md#95-spend-control", "decision-logs.md#adr-062-budget-per-tenant-with-reservations"]
issue: {"repo":"Keshav0375/FinAdvisor","number":429,"id":7043507197,"node_id":"I_kwDOSfd6OM8AAAABo9Nj_Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/429"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the four demo alarms in Terraform, wired to the bootstrap SNS email topic, make the worker emit the month-to-date spend every 60 s, and add an SLO check that reads the `env` run's latency percentiles.

## Description
Why: "Demo: four CloudWatch alarms (CloudWatch free tier covers 10; one SNS email topic, proposed set, ASSUMPTION)" (9.4). SLOs: "TTFT p50 < 2.0 s, p95 < 3.5 s; full answer p95 < 8 s; retrieval stage p95 < 600 ms; rerank p95 < 700 ms (target)" (the hard timeout of rerank is 1,500 ms), measured on the `env` target after warm-up, cold first request excluded.

Build in the E7 `app` stack (`terraform/app/alarms.tf`). All 4 alarms exist only with `profile = demo`; with `profile = prod` this file creates none, and E8-T16 (`alarms_prod.tf`) creates the prod alarms, `fa-api-5xx` and `fa-ttft-p95` included.
| Alarm | Condition |
|---|---|
| `fa-api-5xx` | ALB target 5xx rate or unhealthy host count > 0 for 5 min |
| `fa-ttft-p95` | `chat_ttft_ms` p95 > 3500 for 15 min |
| `fa-llm-spend` | `llm_spend_mtd_usd` >= 20 |
| `fa-outbox-lag` | `outbox_oldest_age_s` > 300 for 10 min |

Why 20: "at 25 it would fire only when every tenant is at its limit" (9.4). It only alarms; the tenant budgets are the stop.

Spend gauge (new `backend/src/observability/spend_gauge.py`, started by the `worker`): every 60 s, list the tenant ids, then for each tenant one short transaction with `app.tenant_id` set, and read `tenant_budget.used_usd` of the current UTC month. Emit `llm_spend_mtd_usd` = the sum (open reservations included; it never reads the ledger). Also emit `budget_used_ratio` (highest `used_usd` / `monthly_budget_usd`; dropped in demo by E8-T3). No policy lets one role see all tenants. A failure logs one line and the loop goes on. Uses the `fa_worker` budget grants of E2-T13.

Each alarm action is the SNS topic ARN read by data source from the bootstrap stack (the topic survives destroy, created by bootstrap, 9.7); `treat_missing_data = notBreaching`. Add `scripts/slo_check.py`: reads a latency report (from E5 `eval-run --target env`) and exits 1 if any SLO line is breached. Breaker open, retrieval-only and `degraded_total` spikes stay dashboard-only (no paging).

Out of scope: AWS Budgets (E7 bootstrap), the SNS topic itself, dashboard (E8-T3), the 14 prod alarms (E8-T16).

Live run: E9-T3 (alarms and SNS), E9-T4 (SLO check on the env), E9-T2 (destroy and sweep).

## Tests
- Unit: `tests/test_slo_check.py`
- Integration: `backend/tests/observability/test_spend_gauge.py` (Postgres container)
- Plan / workflow: `tests/infra/test_alarms.py`, `terraform/app/tests/alarms.tftest.hcl`

## Acceptance criteria
- [ ] Given `terraform plan` on the `app` stack, then exactly 4 `aws_cloudwatch_metric_alarm` resources with the names above, each with `alarm_actions` equal to the bootstrap topic ARN (`tests/infra/test_alarms.py::test_four_alarms` parses `terraform show -json`).
- [ ] Given `terraform test` on the `app` stack in CI, then it passes a run for `profile = demo` with the 4 alarms (`terraform/app/tests/alarms.tftest.hcl`, run `demo_has_four_alarms`).
- [ ] Given the plan with `profile = prod`, then it has none of the alarm resources of `alarms.tf` (`tests/infra/test_alarms.py::test_no_demo_alarms_in_prod`).
- [ ] Given `fa-ttft-p95`, then statistic is p95, threshold 3500, evaluation period totals 15 min (same test).
- [ ] Given the demo plan, then `fa-outbox-lag` has threshold 300 over 10 min; `fa-api-5xx` alarms on unhealthy hosts > 0 or target 5xx rate > 1% over 5 min (1% ASSUMPTION, as E8-T16) (`tests/infra/test_alarms.py::test_5xx_and_outbox`).
- [ ] Given `fa-llm-spend`, then its threshold is 20 with `>=` (`tests/infra/test_alarms.py::test_spend_threshold`).
- [ ] Given two tenants with `used_usd` 3.00 and 4.50 this month and rows of last month, when one gauge tick runs as `fa_worker`, then `llm_spend_mtd_usd` = 7.50; with a fake clock it runs every 60 s (`backend/tests/observability/test_spend_gauge.py::test_sum_and_interval`, Postgres container).
- [ ] Given a report with TTFT p95 4000 ms, when `scripts/slo_check.py` runs, then exit code 1 and the breached line is printed; given a passing report, exit 0 (`tests/test_slo_check.py::test_breach_and_pass`).
- [ ] Given the demo plan JSON, then the SNS topic is read by a data source, the plan creates no `aws_sns_topic`, and `fa-llm-spend` has `actions_enabled` not false and exactly that one ARN in `alarm_actions` (`tests/infra/test_alarms.py::test_spend_alarm_reaches_topic`).
- [ ] Given the `app` plan JSON and `alarms.tf`, then every alarm is a resource of the `app` stack (so `env-down` destroys it), none has `prevent_destroy`, and the SNS topic is not a resource of this stack (`tests/infra/test_alarms.py::test_alarms_destroyed_topic_kept`).
