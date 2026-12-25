---
key: "E8-T4"
title: "Four CloudWatch alarms and SLO checks to the SNS topic"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T3"]
arch_refs: ["deep-dive/09-observability.md#94-alarms-and-slos", "deep-dive/09-observability.md#97-what-survives-destroy", "deep-dive/09-observability.md#910-done-checks", "decision-logs.md#adr-051-observability-and-spend-control-on-aws"]
issue: {"repo":"Keshav0375/FinAdvisor","number":429,"id":7043507197,"node_id":"I_kwDOSfd6OM8AAAABo9Nj_Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/429"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Create the four alarms in Terraform, wired to the bootstrap SNS email topic, and add an SLO check that reads the `env` run's latency percentiles.

## Description
Why: "Four CloudWatch alarms (CloudWatch free tier covers 10; one SNS email topic, proposed set, ASSUMPTION)" (9.4). SLOs: "TTFT p50 < 2.0 s, p95 < 3.5 s; full answer p95 < 8 s; retrieval stage p95 < 600 ms; rerank p95 < 700 ms", measured on the `env` target after warm-up, cold first request excluded.

Build in the E7 `app` stack (`terraform/app/alarms.tf`):
| Alarm | Condition |
|---|---|
| `fa-api-5xx` | ALB target 5xx rate or unhealthy host count > 0 for 5 min |
| `fa-ttft-p95` | `chat_ttft_ms` p95 > 3500 for 15 min |
| `fa-llm-spend` | `llm_spend_mtd_usd` >= 25 |
| `fa-outbox-lag` | `outbox_oldest_age_s` > 300 for 10 min |

Each alarm action is the SNS topic ARN read by data source from the bootstrap stack (the topic survives destroy, created by bootstrap, 9.7); `treat_missing_data = notBreaching`. Add `scripts/slo_check.py`: reads a latency report (from E5 `eval-run --target env`) and exits 1 if any SLO line is breached. Breaker open, retrieval-only and `degraded_total` spikes stay dashboard-only (no paging).

Out of scope: AWS Budgets (E7 bootstrap), the SNS topic itself, dashboard (E8-T3).

## Acceptance criteria
- [ ] Given `terraform plan` on the `app` stack, then exactly 4 `aws_cloudwatch_metric_alarm` resources with the names above, each with `alarm_actions` equal to the bootstrap topic ARN (`tests/infra/test_alarms.py` parses `terraform show -json`).
- [ ] Given `fa-ttft-p95`, then statistic is p95, threshold 3500, evaluation period totals 15 min (same test).
- [ ] Given a report with TTFT p95 4000 ms, when `scripts/slo_check.py` runs, then exit code 1 and the breached line is printed; given a passing report, exit 0 (`tests/test_slo_check.py::test_breach_and_pass`).
- [ ] Given a built env, when `aws cloudwatch set-alarm-state` forces `fa-llm-spend` to ALARM, then the SNS subscriber receives one message (manual check in the E7-T14 run, result noted in the PR).
- [ ] Given `env-down` then `sweep`, then no `fa-*` alarm remains and the SNS topic still exists.
