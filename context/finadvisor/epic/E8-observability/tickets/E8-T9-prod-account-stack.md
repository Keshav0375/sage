---
key: "E8-T9"
title: "Create the prod AWS account stack and block destroy tools"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T3", "E7-T13", "E7-T4"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#146-env-down-and-sweep-d25", "deep-dive/14-delivery-workflows.md#147-ttl-and-spend-guard-d24-d25", "decision-logs.md#adr-059-two-profiles-demo-and-prod"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Keshav has a separate paid AWS account with Terraform state, deploy roles and buckets, and no demo destroy tool can act in it.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): "a separate AWS account on the Paid plan (a Free plan account closes and loses its data). `env-down`, `sweep` and the reapers refuse to run when the account id is the prod account." ADR-059: "a separate AWS account without destroy tools".

Manual step (Keshav): open the account on the Paid plan and apply the stack once from his machine, as for the demo bootstrap. Write the steps in `terraform/README.md`.

Build:
1. Variable `profile` (`demo` | `prod`, default `demo`) on `terraform/bootstrap/` (E7-T3), with its own prod backend (state in the prod account). Demo values do not change.
2. `profile=prod` creates: the S3 bucket (state, persist caches, ledger, `erasure/tombstones/`; versioned, encrypted, Block Public Access, `prevent_destroy`), the GitHub OIDC provider, the roles `plan-ro` and `prod-deploy` (trust only the repository's GitHub environment `prod`), ECR repos `fa-api` and `fa-kong`, one AWS Budget (amount is a variable; default 2,500 USD is an ASSUMPTION from the L1 estimate) and the SNS alarm topic. It creates no `env-admin` or `eval-rw` role, no Lambda reaper and no schedule.
3. `prod-deploy` has an explicit IAM Deny for: `rds:DeleteDBInstance` and `rds:DeleteDBInstanceAutomatedBackup` (except instances named `fa-drill-*`, used by E8-T20), `rds:DeleteDBSnapshot`, `elasticache:DeleteReplicationGroup`, `s3:DeleteBucket`, `s3:DeleteObjectVersion` on the bootstrap bucket (ASSUMPTION on the action list).
4. Put the prod account id in `infra/accounts.json` (`prod_account_id`, E7-T11). `scripts/infra/guard.py::refuse_prod` then stops `env-up`, `env-down`, `sweep`, `cost-check` and both reapers. Rebuild the reaper Lambda package if E7-T17 made one.

Failure: a wrong or missing OIDC trust fails the workflow at login; nothing is created.

Out of scope: RDS and Valkey (E8-T11), the app (E8-T13), the deploy workflow (E8-T16), AWS Organizations and SCPs.

## Acceptance criteria
- [ ] Given `terraform validate`, tflint and checkov with `profile=prod`, then they pass (commands in the PR).
- [ ] Given the prod plan JSON, then there is a versioned, encrypted bucket, roles `plan-ro` and `prod-deploy` only, and no Lambda, schedule, `env-admin` or `eval-rw`; with `profile=demo` the plan is the same as before this ticket (`tests/infra/test_bootstrap_prod_plan.py::test_prod_shape`, `::test_demo_unchanged`).
- [ ] Given the prod plan JSON, then `prod-deploy` has a Deny for each action of item 3 and its trust names only the GitHub environment `prod` (`test_bootstrap_prod_plan.py::test_destroy_denied`, `::test_oidc_trust_prod_only`).
- [ ] Given `infra/accounts.json`, then `prod_account_id` is a 12-digit string and `refuse_prod` with that id exits non-zero (`tests/infra/test_guard.py::test_committed_prod_id`).
- [ ] Given the real account, then `aws freetier get-account-plan-state` shows a paid plan, and `env-down` dispatched with prod credentials stops at the guard (both outputs in the PR).
