---
key: "E8-T16"
title: "Add the deploy-prod workflow with approval and alarm rollback"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T18", "E8-T13", "E8-T4", "E8-T14", "E8-T15", "E8-T12", "E7-T12"]
arch_refs: ["deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#149-failure-modes", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
An approved run puts the image that passed the demo release gate into prod, and rolls back by itself when the deploy is bad.

## Description
For: prod profile. The demo works without this ticket. Why (14.8): "`deploy-prod` ... take the image that passed the demo release gate; manual approval; expand-only migration; ECS rolling update (100% / 200%) with circuit breaker and alarm rollback; drain 120 s, stop timeout 120 s. No blue/green."

Build `.github/workflows/deploy-prod.yml` (dispatch, inputs `sha`, `eval_run_id`, `load_step`):
1. Gate job (demo read role): read `evals/<eval_run_id>/report.json`; fail unless the verdict is pass and it names `sha` (if the E7-T16 report has no sha, add it; ASSUMPTION).
2. All prod jobs use the GitHub environment `prod` with a required reviewer and the role `prod-deploy`. They stop unless the account id equals `prod_account_id` of `infra/accounts.json`.
3. Copy the two images by digest from demo ECR to prod ECR (no rebuild).
4. `scripts/infra/check_expand_only.py`: every Alembic migration added since the deployed sha may only add (no drop, rename, or type change in `upgrade`). The first deploy, with nothing deployed, passes. Then run the `migrate` task and wait for exit 0.
5. Apply `app` with the new digests; `deployment_configuration` has the circuit breaker and `alarms` rollback on variable `rollback_alarm_names` (default `fa-api-5xx`, `fa-ttft-p95`, the prod alarms that E8-T14 creates in `terraform/app/alarms_prod.tf`; `alarms.tf` of E8-T4 creates nothing in prod).
6. Wait until the service is stable. Fail the run if the running task definition is not the new one (it rolled back). Upload the SPA built from the same sha and invalidate CloudFront (ASSUMPTION: 14.8 does not say how the SPA reaches prod).

Rollback by hand: run the workflow with the previous sha and its `eval_run_id`. Write it in `docs/runbooks/deploy-prod.md`.

Out of scope: canary, blue/green, automatic deploy on merge.

## Acceptance criteria
- [ ] Given `actionlint`, then it passes, every action is pinned by SHA, the trigger is `workflow_dispatch` only and each prod job has `environment: prod` (`tests/infra/test_deploy_prod.py::test_workflow_shape`).
- [ ] Given a report with verdict fail, or another sha, then the gate job fails before any prod step (`test_deploy_prod.py::test_gate`).
- [ ] Given a fixture migration with `op.drop_column` or a rename, then `check_expand_only.py` exits non-zero; with `op.add_column` it exits 0 (`test_deploy_prod.py::test_expand_only`).
- [ ] Given the prod plan JSON, then the service has `minimum_healthy_percent=100`, `maximum_percent=200`, circuit breaker rollback and alarm rollback with both alarm names (`tests/infra/test_app_prod_plan.py::test_alarm_rollback`).
- [ ] Given a stubbed `aws` CLI where the primary task definition after wait is the old one, then the run fails (`test_deploy_prod.py::test_rolled_back_is_red`).
- [ ] Given the prod account, when a bad image is deployed on purpose, then ECS rolls back and `/v1/me` still answers 401 without a token (run link in the PR).
