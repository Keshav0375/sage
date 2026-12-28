---
key: "E7-T17"
title: "env-down and sweep: destroy in order, prove zero leftovers"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T13", "E7-T14", "E7-T15"]
arch_refs: ["deep-dive/14-delivery-workflows.md#146-env-down-and-sweep-d25", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#149-failure-modes", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-077-everything-as-code", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "decision-logs.md#adr-059-two-profiles-demo-and-prod"]
issue: {"repo":"Keshav0375/FinAdvisor","number":372,"id":7043451002,"node_id":"I_kwDOSfd6OM8AAAABo9KIeg","url":"https://github.com/Keshav0375/FinAdvisor/issues/372"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the idempotent `env-down` workflow and the `sweep` workflow that fails on any env-tagged or untagged billable leftover, plus the next-day `cost-check`.

## Description
Why ([14.6](../../../arch/deep-dive/14-delivery-workflows.md#146-env-down-and-sweep-d25)): "`env-down` is for demo envs only and refuses the prod account (14.4.1). It is idempotent, safe to re-run, and runs even when `env-up` failed". Steps:
1. Export what must survive to the bootstrap bucket: spend ledger rows, eval reports, env report.
2. Set the desired count of every ECS service of the env to 0 and wait.
3. Destroy `app` and `jobs`; destroy `edge` in parallel (read the `edge` output `cognito_app_client_id` before this step). Then deregister every ACTIVE task definition revision of the env by family name, because `skip_destroy = true` leaves them.
4. Delete S3 object versions and delete markers with a CLI loop, also the CloudFront log bucket; do not rely on `force_destroy` alone.
5. Destroy `core` last: both ALBs, RDS (`skip_final_snapshot=true`, `delete_automated_backups=true`, `deletion_protection=false`), Cognito, SSM, log groups, Glue, Athena, VPC.
6. Mark the registry entry `destroyed`; call `sweep`.

`sweep` fails on any hit: (a) tagging `GetResources` for `env=<env_id>` is empty (INACTIVE task definitions are ignored); (b) Resource Explorer resources without a `project` tag, minus an allowlist, are empty; (c) direct API checks per billable type; (d) `aws-nuke` dry-run as an informational report; (e) next-day `cost-check` through Cost Explorer grouped by tag `env`.

Prod account guard: `env-down`, `sweep` and `cost-check` first call `scripts/infra/guard.py::refuse_prod` with `infra/accounts.json` (E7-T13) and stop with a non-zero exit, before any AWS write, when the account id is the prod account. No input (`force`, `skip_ledger_export`) bypasses it. These workflows are for demo envs only.

Build `.github/workflows/env-down.yml` (inputs `env_id`, `force`, `skip_ledger_export` (default false); also `workflow_call`; `env-admin` role), `sweep.yml` (input `env_id`; `workflow_call` and `workflow_dispatch`), `cost-check.yml` (scheduled next day, informational on Cost Explorer lag) and `scripts/infra/` helpers (`export_ledger`, `empty_buckets`, `sweep_checks.py`). The allowlist (default VPC pieces, service-linked roles, AWS-managed keys, bootstrap ARNs) is a committed file `infra/sweep-allowlist.json`. Step 1 (the runner cannot reach the private RDS) is `aws ecs run-task` of the `ledger-import` task definition (stack `jobs`, E7-T9) with `command` `["src.llm_gateway.ledger_export","export"]`, so the image runs `python -m src.llm_gateway.ledger_export export` (E2-T13). It waits for the task and fails on a non-zero exit code, before any destroy step. It is skipped only when the env has no RDS instance or no `ledger-import` definition (`env-up` failed earlier), or when `skip_ledger_export` is true: the operator then accepts the loss of the unexported ledger rows, and `down-report.json` records the skip. It is also skipped when `registry/<env_id>.json` has no `"migrated": true` (E7-T13): `env-up` failed at or before migrate, so there is no `fa_app` role to log in with and no ledger to lose. `force` unlocks a stuck `use_lockfile`. Outputs `down-report.json` and `sweep-report.json`. `aws-nuke` version pinned; dry-run only, never a real run. Direct checks cover the list in 14.6 (c). `terraform destroy` of `app` and `jobs` needs image variables: pass the manifest digests, or a dummy digest when there is no manifest (ASSUMPTION). Also pass `cognito_app_client_id` (the `edge` output, read before `edge` is destroyed, or a dummy value). `down-report.json` also records the seconds of each step. `terraform destroy` of `core` and `edge` also gets every required variable; secret `TF_VAR`s get dummy values.

Add to `env-up.yml` (E7-T14) a last job, with `preflight` in its `needs`, `if: failure() && !inputs.keep_on_fail && needs.preflight.result == 'success'`, that calls `env-down.yml`. So a failed preflight never destroys an env that already exists.

The target for a destroy is 25 min ([ADR-075](../../../arch/decision-logs.md#adr-075-demo-runs-the-real-kong-path): "the margin is thin", two services and two ALBs). E9-T2 measures it from `down-report.json` and applies the fallback of 14.6 and 14.4 if needed.

Out of scope: the TTL reaper (E7-T20), the Lambda layer (E7-T20).

live run: E9-T2 (destroy, timing, sweep = 0, `cost-check`), E9-T5 (forced failure with auto destroy, `skip_destroy` proof).

## Tests
- Unit: none. The helpers run only against a stubbed or mocked AWS, listed below.
- Integration: `tests/infra/test_sweep.py` (S3 and ECS with moto, recorded responses). The ledger export with Postgres is tested in E2-T13.
- Plan / workflow: `tests/infra/test_workflows.py`, `tests/infra/test_env_down_order.py`, `tests/infra/test_guard.py`

## Acceptance criteria
- [ ] Given a stubbed `aws` CLI and `terraform`, when `env-down` ends, then `down-report.json` has a time for each step, both ALBs and both services are in the destroyed stacks, and the registry status is `destroyed` (`tests/infra/test_env_down_order.py::test_down_report`).
- [ ] Given recorded responses for the checks (a) to (d), then `sweep_checks.py` writes `sweep-report.json` with 0 env-tagged and 0 untagged billable resources and exits 0; one hit in any check makes it exit non-zero; `aws-nuke` is called only as a dry run at the pinned version (`tests/infra/test_sweep.py::test_recorded_responses`).
- [ ] Given a recorded Cost Explorer response grouped by tag `env`, then `cost-check` reports the cost of the env, and with an empty (late) response it only informs and does not fail (`tests/infra/test_sweep.py::test_cost_check`).
- [ ] Given a second `env-down` on the same env, then it exits 0 and changes nothing (`tests/infra/test_workflows.py::test_env_down_idempotent`, moto).
- [ ] Given a stubbed `aws` and `terraform`, then the order is export, desired count 0 on every service, `app`+`jobs` with `edge` in parallel, deregister, S3 versions, `core`, registry, sweep, and each `terraform destroy` of `app` and `jobs` gets all required variables, `cognito_app_client_id` and the image digests included (`tests/infra/test_env_down_order.py::test_order`).
- [ ] Given two families of the env and one of another env with ACTIVE revisions (moto), then only the env revisions are deregistered, and `sweep_checks.py` ignores INACTIVE ones (`tests/infra/test_sweep.py::test_task_definitions`).
- [ ] Given a planted untagged RDS-like fixture, when `sweep_checks.py` runs, then it exits non-zero and names it; with the item in the allowlist it exits 0 (`tests/infra/test_sweep.py::test_flags_leftover`, `::test_allowlist`).
- [ ] Given an S3 bucket with 3 object versions and 1 delete marker, then `empty_buckets` leaves it empty (`tests/infra/test_sweep.py::test_versioned_bucket_emptied`, moto).
- [ ] Given `env-up.yml`, then its last job needs `preflight`, has the condition `failure() && !inputs.keep_on_fail && needs.preflight.result == 'success'` and calls `env-down.yml`, so `keep_on_fail=true` does not destroy (`tests/infra/test_workflows.py::test_env_down_on_failure`).
- [ ] Given a stubbed `get-caller-identity` that returns the prod account id, when `env-down` (also with `force=true`), `sweep` or `cost-check` runs, then it exits non-zero and makes no other AWS call (`tests/infra/test_guard.py::test_destroy_workflows_refuse_prod`).
- [ ] Given a stubbed `aws` CLI, then step 1 calls `run-task` on `ledger-import` with `export`; exit code 1 stops before any destroy; with no RDS instance, `skip_ledger_export=true` or no `"migrated": true`, it is skipped and destroy goes on (`tests/infra/test_env_down_order.py::test_export_is_run_task`).
- [ ] Given `env-up.yml` for an existing `env_id`, when `preflight` fails, then `env-down` is not called (`tests/infra/test_workflows.py::test_no_env_down_on_failed_preflight`).
