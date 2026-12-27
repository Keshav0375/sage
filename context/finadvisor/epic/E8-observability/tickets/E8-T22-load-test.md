---
key: "E8-T22"
title: "Load test prod with a stub OpenAI, a task kill and a Valkey failover"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T19", "E8-T16", "E2-T10", "E2-T11", "E2-T12"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1481-load-test-before-each-load-step", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Each load step is proven at 1.5x its peak with failures, before real users get it.

## Description
For: prod profile. The demo works without this ticket. Why (14.8.1): "1.5x the step's peak for 30 min against a stub OpenAI ($0 of tokens), with one task killed and one Valkey failover; then 10 min at 1 QPS: 600 x $0.00937 = $5.62 (ESTIMATE)". Peaks: L1 / L2 / L3 = 1 / 10 / 50 questions a second.

Build:
1. `tests/load/stub_openai.py` (new): chat stream with the strict answer schema, rerank reply, embeddings, `usage` and the `x-ratelimit-*` headers. Delay and token rate are settings (defaults TTFT 1.57 s, 124 tokens/s, ASSUMPTION).
2. A `kong.yml.tmpl` variable for the OpenAI upstream URL (default: OpenAI). The stub runs as its own Fargate task in the VPC for the test.
3. `tests/load/run.py` (httpx): many test users in test tenants with a high monthly budget, questions through CloudFront, at a set QPS. During the run: stop one task; `aws elasticache test-failover`. Output `load-report.json`.
4. For the run only, raise `waf_rate_limit`, `RATE_LIMIT_USER_PER_MIN` and `RATE_LIMIT_TENANT_PER_MIN` (one load generator has one IP), point Kong to the stub, then restore all. The restore also runs when the test fails.
5. Live check: stub removed, 10 min at 1 QPS.

Pass (ASSUMPTION thresholds): full answers >= 99.5%, TTFT p95 < 3.5 s, full answer p95 < 8 s, DB connections <= 60% of the maximum, no turn failed only because of the Valkey failover, no saved message lost, no Kong fuse 429 (600/min chat, 600/min chat-resume, 1,200/min other routes, per task). Report CPU per turn (over 250 ms means L3 floor 18), budget-row lock time, `api` memory with 2 Presidio processes, and search time.

Run it before launch (L1) and before each later step.

Out of scope: tuning work after a fail (new tickets).

## Acceptance criteria
- [ ] Given the stub, when `tests/load/test_stub_openai.py` calls it, then chat, rerank and embeddings replies parse with the gateway clients and carry `usage` and rate-limit headers.
- [ ] Given compose with Kong pointed at the stub, when `run.py` runs at 1 QPS for 1 min, then `load-report.json` has QPS, error rate, TTFT and total p95 and a verdict, with no call to OpenAI (`tests/load/test_run.py::test_report_on_compose`).
- [ ] Given recorded results below a threshold, then the verdict is fail and the exit code is non-zero (`test_run.py::test_thresholds`).
- [ ] Given a run that fails or is stopped, then limits and the Kong upstream are restored (`test_run.py::test_restore_on_failure`).
- [ ] Given the real L1 test (1.5 QPS, 30 min, one task stopped, one failover), then the report is pass and records CPU per turn, DB connections, fuse 429s, budget-row lock time, memory with 2 Presidio processes and search time (report in the PR).
- [ ] Given the live check, then 10 min at 1 QPS passes and its cost from `llm_ledger` is in the report.
