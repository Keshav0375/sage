---
key: "E9-T10"
title: "Production, paid: load test"
type: "story"
epic: "E9"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E9-T8", "E8-T24"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1481-load-test-before-each-load-step", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery"]
issue: {"repo":"Keshav0375/FinAdvisor","number":533,"id":7324022951,"node_id":"I_kwDOSfd6OM8AAAABtIu4pw","url":"https://github.com/Keshav0375/FinAdvisor/issues/533"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Production, paid: the L1 load step is proven at 1.5x its peak, with one task killed and one Valkey failover, before real users get it.
Keshav starts each step and approves the spend. The demo (E9-T1 to T6) does not wait for this ticket.

## Description
For: prod profile. Why ([07 7.0](../../../arch/deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery), [14.8.1](../../../arch/deep-dive/14-delivery-workflows.md#1481-load-test-before-each-load-step)): "1.5x the peak for 30 min against a stub OpenAI ($0 of tokens), with one task killed and one Valkey failover ... Then 10 min live at 1 QPS: 600 x $0.00937 = $5.62 (ESTIMATE)." Peaks L1 / L2 / L3 = 1 / 10 / 50 questions a second (ASSUMPTION). Run it before launch (L1) and before each later load step.

**Cost (paid).** Stub test: $0 of OpenAI tokens. Live check: $5.62 (ESTIMATE, 14.8.1). The stub task and the extra `api` size run on top of prod at about $0.50 an hour (ESTIMATE, [02 2.5](../../../arch/deep-dive/02-quality-attributes.md#25-cost-monthly-us-east-1)); `api` at 2 vCPU is about $0.079 per task hour (ESTIMATE) (same source).

**Steps** (the sequence is in `docs/runbooks/launch-gate.md`, E8-T24; Keshav starts and approves):
1. Announce a maintenance window: with `load_test=true` every user gets stub answers, and during the revert `/llm/*` calls fail until the new `kong` tasks run.
2. PR 1: `load_test=true` (stub, `OPENAI_UPSTREAM_URL`, raised `waf_rate_limit`, `RATE_LIMIT_USER_PER_MIN`, `RATE_LIMIT_TENANT_PER_MIN`). Merge. `gh workflow run infra-prod.yml` FIRST, then `gh workflow run deploy-prod.yml -f manifest=current -f scope=backend`.
3. Run `python tests/load/run.py` at 1.5 QPS for 30 minutes with one task stopped and one `aws elasticache test-failover` (flags as the runbook gives them). `run.py` enables the test users, sets random passwords in memory and disables them after the run. Also run the fuse check and the idle keep-alive check (public 300 s and api 305 s; internal 120 s and Kong 125 s). Keep `load-report.json`.
4. 2 vCPU check: after step 3, PR 1b sets `load_step=L2` in `terraform/app/` only; merge, `gh workflow run deploy-prod.yml -f manifest=current -f scope=backend`; run `python tests/load/run.py` again with the stub still on, and raise the QPS until `open_streams` is above 60 per task and the service scales out (rate and time: ASSUMPTION, written in the report); check the task sizes of 07 and the `open_streams` target (60 per 2 vCPU task, 30 per process) with `API_WORKERS=2`; write the final value. PR 2 reverts PR 1 and PR 1b (ASSUMPTION).
5. PR 2: revert. `deploy-prod` FIRST, then `infra-prod` (the security group cannot be deleted while the stub runs). Do this also after a failed or stopped test. No hand change.
6. Live check with the stub removed: `run.py` at 1 QPS for 10 minutes. Then `gh workflow run drift.yml`.

**When a step fails:** stop. Open a fix PR with a regression test in the epic that owns the code. After the merge, run the step again. Run the revert (step 5) first. Tuning after a fail is a new ticket, and the test runs again.

Out of scope: the rollback drill (E9-T11), the restore drill (E9-T9).

## Tests
No new script. Used:
- `tests/load/run.py`, `tests/load/stub_openai.py`, `docs/runbooks/launch-gate.md`, the `load_test` variables (E8-T24).
- `infra-prod.yml` (E8-T14), `deploy-prod.yml` (E8-T18), `drift.yml` (E8-T10).
- Owner tests (run in CI): `tests/load/test_run.py`, `tests/infra/test_load_stub_plan.py` (E8-T24).

## Acceptance criteria
- [ ] AC1: The real L1 test (1.5 QPS, 30 minutes, one task stopped, one failover) gives `load-report.json` verdict pass: full answers >= 99.5%, TTFT p95 < 3.5 s, full answer p95 < 8 s, DB connections <= 60% of the maximum, no turn failed only because of the failover, no saved message lost, no fuse 429 from the api, no 429 from Kong on `/llm/*`, no 502 (report in the PR).
- [ ] AC2: The report records CPU per turn, budget-row lock time, `api` memory with 2 Presidio processes and search time. CPU over 250 ms per turn is noted as an L3 floor of 18 tasks (report in the PR).
- [ ] AC3: Requests over the fuse value per task (`chat` 600, `chat-resume` 600, other `/v1/` 1,200 per minute) get 429; values that the test shows are wrong are changed by PR (report in the PR).
- [ ] AC4: With `api` at 2 vCPU and `API_WORKERS=2` (`load_step=L2`, set by PR 1b, reverted by PR 2), CloudWatch shows `open_streams` per process, the service scales out on it, and the final target value is in the report.
- [ ] AC5: Connections left idle past both ALB timeouts give no 502 on the next request: `HTTPCode_ELB_502_Count` = 0 on both ALBs (in the report).
- [ ] AC6: After the revert, `infra-prod` and `drift` show 0 changes: the stub and the raised limits are gone, also after a failed test (run links in the PR).
- [ ] AC7: The live check (stub removed) passes for 10 minutes at 1 QPS and its cost from `llm_ledger` is in the report (600 x $0.00937 = $5.62, ESTIMATE).
- [ ] AC8: All test users are disabled after the run and no password is in a file or log (`aws cognito-idp admin-get-user` shows `Enabled: false`; output in the PR).
