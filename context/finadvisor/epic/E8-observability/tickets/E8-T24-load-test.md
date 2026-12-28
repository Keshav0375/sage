---
key: "E8-T24"
title: "Add the stub OpenAI and the load test script"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T3", "E2-T12", "E2-T13", "E2-T14", "E2-T16", "E8-T18", "E8-T20", "E8-T21"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1481-load-test-before-each-load-step", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests"]
issue: {"repo":"Keshav0375/FinAdvisor","number":510,"id":7315821064,"node_id":"I_kwDOSfd6OM8AAAABtA6SCA","url":"https://github.com/Keshav0375/FinAdvisor/issues/510"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A stub OpenAI and a load script can prove each load step at 1.5x its peak, with failures, and a short run on the local compose stack tests them.

## Description
For: prod profile. The demo works without this ticket. Why (07 7.0): "1.5x the peak for 30 min against a stub OpenAI ($0 of tokens), with one task killed and one Valkey failover. It also checks the api fuse, that Kong answers no 429 on `/llm/*`, and `open_streams` with `API_WORKERS=2`. Then 10 min live at 1 QPS: 600 x $0.00937 = $5.62 (ESTIMATE)." Peaks L1 / L2 / L3 = 1 / 10 / 50 questions a second (ASSUMPTION).

Build:
1. `tests/load/stub_openai.py`: chat stream with the strict answer schema, rerank reply, embeddings, `usage` and `x-ratelimit-*` headers. Delay and token rate are settings (defaults TTFT 1.57 s, 124 tokens/s, ASSUMPTION). The stub cites the first source of the prompt with a quote from it, so the smoke check of `_deploy` passes against the stub.
2. For the run only, the stub runs as its own Fargate task in the VPC and Kong's upstream (`OPENAI_UPSTREAM_URL`, E2-T5) points to it (item 4). The stub runs from the `fa-api` image (add `tests/load/stub_openai.py` to it, and let `.dockerignore` pass it; ASSUMPTION). With `load_test=true` (default `false`), `terraform/core/` makes its roles, its security group (inbound from `kong`, outbound 443), its log group and the `kong` outbound rule for its port; `terraform/app/` makes its task definition, a one-task service and a stable name (ECS service discovery, ASSUMPTION). `OPENAI_UPSTREAM_URL` is set only with `load_test=true`; this is the one AWS use of that setting.
3. `tests/load/run.py` (httpx): test users in test tenants with a high monthly budget (the operator creates them once with `ops-prod` `tenant-create` and `user-create`, E8-T20; `launch-gate.md` lists these runs; ASSUMPTION), questions through CloudFront at a set QPS. During the run: stop one task; `aws elasticache test-failover`. Output `load-report.json`. `run.py` sets a random password per test user with `admin-set-user-password` (operator credentials, ASSUMPTION), uses it in memory only, and disables the users after the run. `run.py` enables the test users before the run (`admin-enable-user`).
4. For the run only, the stub, `OPENAI_UPSTREAM_URL`, `waf_rate_limit` (E8-T14; one load generator has one IP), `RATE_LIMIT_USER_PER_MIN` and `RATE_LIMIT_TENANT_PER_MIN` are committed variables (`load_test=true`) merged by PR and applied with `infra-prod` and `deploy-prod manifest=current`. A second PR (PR 2) reverts them, and also PR 1b of item 7, and the same two runs restore, also after a failed test. Run `infra-prod` first to start, and `deploy-prod` first to revert, because the security group cannot be deleted while the stub runs. No hand change (16.1). The values are in the Terraform rows of 16.2: "Task definitions, services, autoscaling" (`terraform/app/`) and "CloudFront, WAF rules" (`terraform/edge/`). Write these steps in `docs/runbooks/launch-gate.md`. While `load_test=true` the stub is the only upstream of prod Kong, so every user gets stub answers, and during the revert `/llm/*` calls fail until the new `kong` tasks run. Announce a maintenance window for both (ASSUMPTION); `docs/runbooks/launch-gate.md` says this first. At start the `kong` service `depends_on` the stub service, which has `wait_for_steady_state = true`.
5. Fuse check (08 8.3 row 5, ESTIMATE): `chat` 600, `chat-resume` 600, other `/v1/` 1,200 per minute per task, each process limits to the value / `API_WORKERS`. Change the values if the test shows they are wrong. Live run: E9-T10.
6. 502 and keep-alive test: leave connections idle longer than the ALB idle timeouts (public 300 s, api keep-alive 305 s; internal 120 s, Kong 125 s), then send the next request.
7. Task sizes and scaling (all ESTIMATE): `run.py` and `docs/runbooks/launch-gate.md` must support a check of the sizes of 07 and of the `open_streams` target (60 per 2 vCPU task, 30 per process) with `API_WORKERS=2`, and a place for the final value. The check runs `api` with 2 vCPU (`load_step=L2` in `terraform/app/` only), set by its own PR 1b after the L1 test and reverted by PR 2 (E9-T10). CPU over 250 ms per turn means the L3 floor is 18 tasks. Live run: E9-T10.
8. Live check: `run.py` and `docs/runbooks/launch-gate.md` must support a run with the stub removed, 10 min at 1 QPS. Live run: E9-T10.
9. CI (14.3): add a step for `tests/load` to the existing `compose` job of `ci-compose.yml` (file from E2-T3). It runs `tests/load/test_stub_openai.py` and `test_run.py` on the compose stack of that job; install there what they need. `ci-compose.yml` runs on every PR. No new job.
Pass of the load test (ASSUMPTION thresholds): full answers >= 99.5%, TTFT p95 < 3.5 s, full answer p95 < 8 s, DB connections <= 60% of the maximum, no turn failed only because of the Valkey failover, no saved message lost, no fuse 429 from the api, no 429 from Kong on `/llm/*`, no 502. Report CPU per turn, budget-row lock time, `api` memory with 2 Presidio processes, and search time.

The runbook says: run it before launch (L1) and before each later step. The real test, the 2 vCPU check and the 10-minute live check are E9-T10; `run.py` does them and records them.

Out of scope: tuning work after a fail (new tickets), the rollback drill (E9-T11), the restore drill (E8-T22). Live run: E9-T10.

## Tests
- Unit: `tests/load/test_stub_openai.py` (`test_replies_parse_and_verify`), `tests/load/test_run.py` (`test_thresholds`, `test_user_passwords`, `test_faults_and_report_fields`, `test_idle_502`, `test_cost_from_ledger`, `test_runbook_restore_step`).
- Integration: `tests/load/test_run.py` (`test_report_on_compose`, `test_fuse_429_on_compose`), on the compose stack with Postgres, Valkey and Kong.
- Plan / workflow: `tests/infra/test_load_stub_plan.py` (`test_stub_off_and_on`, `test_l2_scaling`, `test_keepalive_over_idle`), `tests/ci/test_ci_workflow.py::WorkflowPolicyTest::test_compose_runs_load_tests`.

## Acceptance criteria
- [ ] Given the stub, then its chat, rerank and embeddings replies parse with the gateway clients and carry `usage` and rate-limit headers; the chat reply cites the first source of the prompt with a quote from it and the verifier accepts its answer (`tests/load/test_stub_openai.py::test_replies_parse_and_verify`).
- [ ] Given compose with Kong pointed at the stub, when `run.py` runs at 1 QPS for 1 minute, then `load-report.json` has QPS, error rate, TTFT and total p95 and a verdict, with no call to OpenAI (`tests/load/test_run.py::test_report_on_compose`).
- [ ] Given recorded results below a threshold, then the verdict is fail and the exit code is not 0; the runbook has the revert PR and the two runs, also for a failed or stopped test (`test_run.py::test_thresholds`, `::test_runbook_restore_step`).
- [ ] Given a stubbed `aws` CLI, then each test user is enabled before the run and gets its own random password, no password is written to a file or log, and all test users are disabled after the run, also a failed one (`test_run.py::test_user_passwords`).
- [ ] Given a stubbed `aws` CLI and recorded results, then `run.py` stops one task and calls `aws elasticache test-failover` during the run, and the report has every value of the pass rule and of the report list above (`tests/load/test_run.py::test_faults_and_report_fields`).
- [ ] Given compose with a low fuse value, when requests go over it, then the api answers 429 and the report counts it (`tests/load/test_run.py::test_fuse_429_on_compose`).
- [ ] Given the prod plan with `load_step=L2`, then `api` has 2 vCPU, `API_WORKERS=2` and scales on `open_streams` with target 60 (`tests/infra/test_load_stub_plan.py::test_l2_scaling`).
- [ ] Given the prod plan, then the public ALB idle timeout is 300 s with api keep-alive 305 s, and the internal one 120 s with Kong 125 s (`tests/infra/test_load_stub_plan.py::test_keepalive_over_idle`); given `run.py` with the idle wait set short in the test, then it sends the next request after the wait and a 502 gives verdict fail (`tests/load/test_run.py::test_idle_502`).
- [ ] Given `docs/runbooks/launch-gate.md`, then it has the maintenance window first, the PRs (PR 1, PR 1b for `load_step`, PR 2 that reverts both) with their `infra-prod` and `deploy-prod` order, the `drift` check with 0 changes after the revert, and the 10-minute live check at 1 QPS with its cost from `llm_ledger` (`tests/load/test_run.py::test_runbook_restore_step`).
- [ ] Given the prod plan with `load_test=false`, then there is no stub resource, no extra rule and no `OPENAI_UPSTREAM_URL`; with `true`, all are there (`tests/infra/test_load_stub_plan.py::test_stub_off_and_on`).
- [ ] Given a failing test in `tests/load/test_stub_openai.py` or `test_run.py`, then the `compose` job of `ci-compose.yml` fails (`tests/ci/test_ci_workflow.py::WorkflowPolicyTest::test_compose_runs_load_tests`).
- [ ] Given recorded ledger rows of a run, then the report has its cost from `llm_ledger` (`tests/load/test_run.py::test_cost_from_ledger`).
