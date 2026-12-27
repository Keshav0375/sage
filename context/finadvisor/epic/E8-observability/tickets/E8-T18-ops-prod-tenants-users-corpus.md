---
key: "E8-T18"
title: "Add ops-prod: first prod tenants, users and corpus"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T8", "E7-T20", "E8-T16", "E4-T2", "E4-T10"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "decision-logs.md#adr-077-everything-as-code"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
An approved `ops-prod` run creates prod tenants and users and loads the public corpus, and the first prod deploy passes its smoke check.

## Description
For: prod profile. The demo works without this ticket. Why (14.5 row 8d): "`ops-prod` (approval, role `prod-deploy`) | action | run-tasks: `tenant-create`, `user-create` (Cognito user and `users` row together), `ingest` (public corpus), `index-flip` (E7-T20), `restore` (E8-T20)".

Build:
1. `.github/workflows/ops-prod.yml`: `workflow_dispatch` only, input `action` (`tenant-create`, `user-create`, `ingest`, `index-flip`) and the inputs of that action. GitHub environment `prod` (required reviewer), role `prod-deploy`. It stops unless the account id is `prod_account_id` of `infra/accounts.json`. Each action is one `aws ecs run-task` of a job in the `jobs` stack; it waits and fails on a non-zero exit code. `restore` is added by E8-T20.
2. `tenant-create` (command of the api image): inputs `slug`, `kind` (`firm`, `public`), `monthly_budget_usd`, `llm_egress_ack`. Runs as `fa_owner` with the same task role rules and RLS policy as `seed` (E4-T10). No migration creates the `public` row, so `kind=public` writes it with `PUBLIC_TENANT_ID` (`backend/src/db/rls.py`). A second run changes no row.
3. `user-create` (`scripts/ops/cognito_user.py`, 16.2): inputs email, tenant slug, `role`, `tier`, `jurisdictions`. Creates the Cognito user (with `custom:tenant_id` and `custom:role`) and the `users` row together, as `fa_owner`. Its role has `cognito-idp:AdminCreateUser` and `AdminSetUserPassword` on the prod pool. The email is an input and is never committed. It also lists pool users without a tenant claim (the drift check of 16.2). The run-task runs the api image, so the command must be inside that image.
4. `ingest`: the `ingest` job (with its `kong` sidecar), as `fa_worker`, for the public corpus (E4-T2 and the other public sources that are built).
5. `index-flip`: starts the job that E7-T20 builds, as `fa_worker`.
6. Job task definitions are in `terraform/jobs/` and task roles in `core` (14.4). Add the `tenant-create` and `user-create` definitions and roles if E7-T8 and E8-T11 did not.
7. Smoke tenant and user (15.6): "tenant `smoke` with a $5 monthly budget (ASSUMPTION), one Cognito user, the login method of `80-smoke`, password in SSM". The job reads the password from an SSM SecureString through the task `secrets`; it is never a workflow input or a log line.

**First prod deploy** (14.4.1), after `infra-prod` (step 1, E8-T12). Write these steps in `docs/runbooks/deploy-prod.md`:
- Step 2: `deploy-prod` with `scope=data` (`jobs`, migrate, schema-check). It writes no manifest.
- Step 3: `tenant-create` (`public`, `smoke` and the first real tenants), `user-create` (the smoke user and the first users), then `ingest`.
- Step 4: `deploy-prod` with `scope=all`. The first `app` apply makes all three services; the smoke check runs once, after it (ASSUMPTION). It writes the baseline manifest.

Failure: a red action changes only what its job committed; run it again. A failed first deploy stops the job; there is no older manifest and DNS does not point to prod.

Out of scope: the cutover (E8-T19), `restore` (E8-T20), the job behind `index-flip` (E7-T20).

## Acceptance criteria
- [ ] Given `actionlint`, then `ops-prod.yml` passes, the only trigger is `workflow_dispatch`, the job has `environment: prod`, every action is pinned by SHA and another account id stops before `run-task` (`tests/ci/test_ops_prod.py::test_workflow_shape`).
- [ ] Given a stubbed `aws` CLI, when each action runs, then the matching job starts; an exit code other than 0 makes the workflow red (`test_ops_prod.py::test_actions`).
- [ ] Given a migrated database, when `tenant-create` runs twice for `public` and `smoke`, then each row exists once, `public` has `PUBLIC_TENANT_ID` and `smoke` has `monthly_budget_usd` 5 (`backend/tests/integration/test_ops_jobs.py::test_tenant_create`).
- [ ] Given a stubbed Cognito, when `user-create` runs, then one Cognito user has the two custom attributes and one `users` row has its `sub`; a failed row insert leaves no usable account after a rerun; no password or email is logged (`test_ops_jobs.py::test_user_create`).
- [ ] Given the built api image, then `docker run <image> jobs tenant-create --help` and `docker run <image> jobs user-create --help` exit 0 (ASSUMPTION on the command names; commands in the PR).
- [ ] Given the prod plan JSON, then only `migrate`, `seed`, `tenant-create` and `user-create` read the `fa_owner` password, and the `user-create` role has the two Cognito actions on the prod pool only (`tests/infra/test_ops_jobs_plan.py::test_roles`).
- [ ] Given the real first deploy, then steps 2 to 4 are green, the smoke check has a `citation` and `done`, is not `degraded` and adds a ledger row, and `releases/<env>.json` holds the baseline manifest (run links in the PR).
