---
key: "E7-T11"
title: "env-down and sweep: destroy in order, prove zero leftovers"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T10"]
arch_refs: ["deep-dive/14-delivery-workflows.md#146-env-down-and-sweep-d25", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#149-failure-modes", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "decision-logs.md#adr-053-build-order-walking-skeleton-and-lanes", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "decision-logs.md#adr-059-two-profiles-demo-and-prod"]
issue: {"repo":"Keshav0375/FinAdvisor","number":372,"id":7043451002,"node_id":"I_kwDOSfd6OM8AAAABo9KIeg","url":"https://github.com/Keshav0375/FinAdvisor/issues/372"}
branch: null
pr: null
updated: "2026-12-26"
---
## Summary
Add the idempotent `env-down` workflow and the `sweep` workflow that fails on any env-tagged or untagged billable leftover, plus the next-day `cost-check`.

## Description
Why (14.6): "`env-down` is idempotent, safe to re-run, and runs even when `env-up` failed" with steps: 1 export what must survive (spend ledger rows, eval reports, env report) to the bootstrap bucket; 2 ECS desired count 0 and wait; 3 in parallel destroy `edge` and `app`; 4 delete S3 object versions and delete markers with a CLI loop, "do not rely on `force_destroy` alone"; 5 destroy `core` (RDS `skip_final_snapshot=true`, `delete_automated_backups=true`); 6 mark the registry destroyed; call `sweep`. "`sweep` fails on any hit: (a) tagging `GetResources` for `env=<env_id>` empty; (b) Resource Explorer resources without a `project` tag, minus an allowlist, empty; (c) direct API checks per billable type; (d) `aws-nuke` dry-run as an informational report; (e) next-day `cost-check` through Cost Explorer grouped by tag `env`."

Prod account guard: `env-down`, `sweep` and `cost-check` first call `scripts/infra/guard.py::refuse_prod` with `infra/accounts.json` (E7-T10) and stop with a non-zero exit, before any AWS write, when the account id is the prod account. No input (`force`, `skip_ledger_export`) bypasses it. These workflows are for demo envs only.

Build `.github/workflows/env-down.yml` (inputs `env_id`, `force`, `skip_ledger_export` (default false); also `workflow_call`; `env-admin` role), `sweep.yml`, `cost-check.yml` (scheduled next day, informational on Cost Explorer lag) and `scripts/infra/` helpers (`export_ledger`, `empty_buckets`, `sweep_checks.py`). The allowlist (default VPC pieces, service-linked roles, AWS-managed keys, bootstrap ARNs) is a committed file `infra/sweep-allowlist.json`. Step 1 (the runner cannot reach the private RDS) is `aws ecs run-task` of the `ledger-import` task definition (E7-T10) with `command` `["src.llm_gateway.ledger_export","export"]`, so the image runs `python -m src.llm_gateway.ledger_export export` (E2-T11). It waits for the task and fails on a non-zero exit code, before any destroy step. It is skipped only when the env has no RDS instance or no `ledger-import` definition (`env-up` failed earlier), or when `skip_ledger_export` is true: the operator then accepts the loss of the unexported ledger rows, and `down-report.json` records the skip. It is also skipped when `registry/<env_id>.json` has no `"migrated": true` (E7-T10): `env-up` failed at or before migrate, so there is no `fa_app` role to log in with and no ledger to lose. `force` unlocks a stuck `use_lockfile`. Outputs `down-report.json` and `sweep-report.json`. `aws-nuke` version pinned; dry-run only, never a real run. Direct checks cover the list in 14.6 (c).

Out of scope: the TTL reaper (E7-T15), the Lambda layer (E7-T15).

## Acceptance criteria
- [ ] Given a built env, when `env-down` then `sweep` run, then total wall time is <= 25 min (recorded in `down-report.json`), `sweep-report.json` shows 0 env-tagged and 0 untagged billable resources, and the registry status is `destroyed` (run links in the PR).
- [ ] Given `env-down` is run a second time on the same env, then it exits 0 and changes nothing (`test_workflows.py::test_env_down_idempotent` over a moto-backed run of the scripts).
- [ ] Given a planted untagged RDS-like fixture (unit test with a stubbed API response), when `sweep_checks.py` runs, then it exits non-zero and names the resource; with the planted item in the allowlist it exits 0 (`tests/infra/test_sweep.py::test_flags_leftover`, `::test_allowlist`).
- [ ] Given an S3 bucket with 3 object versions and 1 delete marker, when `empty_buckets` runs, then the bucket is empty and deletable (`tests/infra/test_sweep.py::test_versioned_bucket_emptied`, moto).
- [ ] Given `env-up` failed midway, when `env-down` runs, then it completes and the sweep is green (forced-failure run link from E7-T10).
- [ ] Given a stubbed `get-caller-identity` that returns the prod account id, when `env-down` (also with `force=true`), `sweep` or `cost-check` runs, then it exits non-zero and no other AWS call is made (`tests/infra/test_guard.py::test_destroy_workflows_refuse_prod`).
- [ ] Given a stubbed `aws` CLI, when `env-down` step 1 runs, then it calls `ecs run-task` on `ledger-import` with that command; a task exit code of 1 stops the workflow before any destroy step; with no RDS instance, with `skip_ledger_export=true`, or with a registry entry without `"migrated": true`, it is skipped and the destroy steps run (`tests/infra/test_env_down_order.py::test_export_is_run_task`).
