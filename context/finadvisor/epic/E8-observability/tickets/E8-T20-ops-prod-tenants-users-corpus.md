---
key: "E8-T20"
title: "Add the ops-prod workflow with tenant, user and ingest jobs"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T9", "E7-T25", "E8-T18", "E4-T2", "E4-T10"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":505,"id":7315817592,"node_id":"I_kwDOSfd6OM8AAAABtA6EeA","url":"https://github.com/Keshav0375/FinAdvisor/issues/505"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
`ops-prod` is built to create prod tenants and users and load the public corpus after an approval, and the prod deploy runbook is written.

## Description
For: prod profile. The demo works without this ticket. Why (14.5 row 8d): "`ops-prod` (approval, role `prod-deploy`) | action | run-tasks: `tenant-create`, `user-create` (Cognito user and `users` row together), `ingest` (public corpus), `index-flip` (E7-T25), `restore` (E8-T22)".

Build:
1. `.github/workflows/ops-prod.yml`: `workflow_dispatch` only, input `action` (`tenant-create`, `user-create`, `ingest`, `index-flip`) and the inputs of that action. GitHub environment `prod` (required reviewer), role `prod-deploy`. It stops unless the account id is `prod_account_id` of `infra/accounts.json`. Each action is one `aws ecs run-task` of a job in the `jobs` stack; it waits and fails on a non-zero exit code. `restore` is added by E8-T22.
2. `tenant-create` (command of the api image): inputs `slug`, `kind` (`firm`, `public`), `monthly_budget_usd`, `llm_egress_ack`. Runs as `fa_owner` with the same task role rules and RLS policy as `seed` (E4-T10). No migration creates the `public` row, so `kind=public` writes it with `PUBLIC_TENANT_ID` (`backend/src/db/rls.py`). A second run changes no row.
3. `user-create` (`backend/src/ops/cognito_user.py`): inputs email, tenant slug, `role`, `tier`, `jurisdictions`. Creates the Cognito user (with `custom:tenant_id` and `custom:role`) and the `users` row together, as `fa_owner`. Its role has `AdminCreateUser`, `AdminSetUserPassword`, `AdminGetUser`, `ListUsers` on the prod pool (the last two ASSUMPTION, needed by 16.2). The email is an input and is never committed. It also lists pool users without a tenant claim (the drift check of 16.2). The run-task runs the api image, so the command must be inside that image.
4. `ingest`: the `ingest` job (with its `kong` sidecar), as `fa_worker`, for the public corpus (E4-T2 and the other public sources that are built). With the input `fixture` it loads a copy of the committed synthetic document into tenant `smoke` instead, with a `doc_key` and one content line that hold the run id, so each drill has a new `doc_key` and `sha256`; it prints the `doc_key`. This is for the restore drill of E8-T22 (ASSUMPTION).
5. `index-flip`: starts the job that E7-T25 builds, as `fa_worker`. `index-flip` takes `gen` or `rollback`.
6. Job task definitions are in `terraform/jobs/` and task roles in `core` (14.4). Add the `tenant-create` and `user-create` definitions and roles if E7-T9 and E8-T13 did not. Add `jobs tenant-create` and `jobs user-create` to `backend/src/entrypoint.py`. Each definition has `command` `["jobs","<name>"]` on the image ENTRYPOINT; `ops-prod` overrides it with that list plus the input flags.
7. Smoke tenant and user (15.6): "tenant `smoke` with a $5 monthly budget (ASSUMPTION), one Cognito user, the login method of `80-smoke`, password in SSM". The job reads the password from an SSM SecureString through the task `secrets`; it is never a workflow input or a log line. The `user-create` definition also has `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID` and `COGNITO_REGION`, and the secret `SMOKE_USER_PASSWORD`; the smoke user has tier 1, jurisdictions US. Add the read of that parameter to the `user-create` execution role in `core`; run `infra-prod` before the job (runbook step 3).

8. `docs/runbooks/deploy-prod.md` (a document; do not run it here; E9-T7 follows it and corrects it). Sections:
   - First deploy (14.4.1), in this order. Step 0, in order: open the separate prod account on the Paid plan; set MFA on root; buy the domain; apply `terraform/bootstrap/` with `profile=prod` from a laptop (it holds the grants of E8-T18, T19, T22), keep the plan; confirm the SNS email; commit the real 12-digit `prod_account_id` in `infra/accounts.json` (rebuild the reaper Lambda package if E7-T20 made one); after the merge, from a laptop with demo credentials, apply `terraform/bootstrap/` with `profile=demo` (the repository policy and the bucket policy of E8-T9 item 5), keep the plan. Until that commit `infra-prod` stops. Step 1: `infra-prod` (`dns-prod`, `core`, `edge`; E8-T14); it pauses for approval. While certificate validation waits, point the registrar at the zone name servers (`aws route53 get-hosted-zone`); on a timeout run again, nothing is created twice. Then check: the three certificates (`origin.`, `app.`, internal Kong name) are `ISSUED`; `aws rds describe-db-instances` shows `MultiAZ: true`; `aws elasticache describe-replication-groups` shows automatic failover `enabled`; a second run shows 0 changes in every stack; the state holds no secret value except the header, and `terraform plan` with `plan-ro` and no secret variables shows 0 changes. Step 2: `deploy-prod` with `manifest=new`, `scope=data` (`jobs`, migrate, schema-check); it writes no manifest. Step 3: `infra-prod` again (E8-T20 changed `core`), then `ops-prod` `tenant-create` (`public`, `smoke`, the first real tenants), `user-create` (the smoke user and the first users), `ingest`. Step 4: `deploy-prod` with `scope=all`; the first `app` apply makes all three services, the smoke check runs once, after it (ASSUMPTION), and writes the baseline manifest. A failed first deploy stops the job; there is no older manifest and DNS does not point to prod.
   - Checks after step 4: smoke check with `citation` and `done`, not `degraded`, a new ledger row; `releases/<env>.json` holds the baseline manifest; `deploy-prod` with `manifest=new`, `scope=spa`, then `aws s3api head-object` on `releases/spa/<sha>.zip` and `GET https://<CloudFront domain>/` is 200; healthy tasks, `api` and `kong` in 2 zones; `drift` shows 0 changes and the same task counts; the per-minute `SampleCount` of `open_streams` equals the number of `api` processes; `set-alarm-state` on `fa-openai-tier-cap` gives the subscriber one message; a `schema-check` task stopped with a non-zero exit code gives one message.
   - A normal deploy. `current` after a key rotation. Rollback by hand: run `deploy-prod` with a manifest version id that passed before, never an old sha; order SPA, `worker`, `api`, `kong`, `jobs`. What stays: the migration. Data damage: E8-T22.
   - Images: keep the section that E8-T17 wrote in this file (copy tool, trust policy, verify command).

Failure: a red action changes only what its job committed; run it again.

Out of scope: `restore` (E8-T22), the job behind `index-flip` (E7-T25). Live run: E9-T7.

## Tests
- Unit: `tests/ci/test_ops_prod.py` (`test_workflow_shape`, `test_actions`, `test_runbook_first_deploy`).
- Integration: `backend/tests/integration/test_ops_jobs.py` (`test_tenant_create`, `test_user_create`, `test_list_users_without_tenant`, `test_smoke_user`); `tests/compose/check_compose.sh` (step `ops-jobs-help`).
- Plan / workflow: `tests/infra/test_ops_jobs_plan.py` (`test_roles`).

## Acceptance criteria
- [ ] Given `actionlint`, then `ops-prod.yml` passes, the only trigger is `workflow_dispatch`, the job has `environment: prod`, every action is pinned by SHA and another account id stops before `run-task` (`tests/ci/test_ops_prod.py::test_workflow_shape`).
- [ ] Given a stubbed `aws` CLI, when each action runs, then the matching job starts; an exit code other than 0 makes the workflow red (`test_ops_prod.py::test_actions`; `index-flip` passes `gen` or `rollback` to the job; `ingest` with `fixture` loads a copy of the synthetic document into tenant `smoke` and prints its `doc_key`; two `fixture` runs give two different keys).
- [ ] Given a migrated database, when `tenant-create` runs twice for `public` and `smoke`, then each row exists once, `public` has `PUBLIC_TENANT_ID` and `smoke` has `monthly_budget_usd` 5 (`backend/tests/integration/test_ops_jobs.py::test_tenant_create`).
- [ ] Given a stubbed Cognito, when `user-create` runs, then one Cognito user has the two custom attributes and one `users` row has its `sub`; a failed row insert leaves no usable account after a rerun; no password or email is logged (`test_ops_jobs.py::test_user_create`).
- [ ] Given the built api image, then `docker run <image> jobs tenant-create --help` and `docker run <image> jobs user-create --help` exit 0 (ASSUMPTION on the command names; `tests/compose/check_compose.sh`, step `ops-jobs-help`).
- [ ] Given the prod plan JSON, then only `migrate`, `seed`, `tenant-create` and `user-create` read the `fa_owner` password, the `user-create` role has `AdminCreateUser`, `AdminSetUserPassword`, `AdminGetUser`, `ListUsers` on the prod pool only, and the `user-create` definition has `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `COGNITO_REGION` and the secret `SMOKE_USER_PASSWORD`, and the `user-create` execution role can read the `SMOKE_USER_PASSWORD` parameter (`tests/infra/test_ops_jobs_plan.py::test_roles`).
- [ ] Given a stubbed pool with users with and without `custom:tenant_id`, when the list runs, then it prints only the users without the claim (`test_ops_jobs.py::test_list_users_without_tenant`).
- [ ] Given the smoke user is created, then it has tier 1 and jurisdictions US (`test_ops_jobs.py::test_smoke_user`).
- [ ] Given `docs/runbooks/deploy-prod.md`, then it has steps 0 to 4 in order, step 0 (Paid plan, MFA on root, domain, `bootstrap` with `profile=prod` and the grants, SNS email, `prod_account_id`, reaper package, `bootstrap` apply with `profile=demo`), the step 1 name server delegation and checks (certificates `ISSUED`, `MultiAZ`, failover `enabled`, second run 0 changes, no secret in state, `plan-ro` plan), the checks after step 4 and the sections of item 8 (the images section of E8-T17 included), and each workflow, action and input that it names exists in `.github/workflows/` (`tests/ci/test_ops_prod.py::test_runbook_first_deploy`).
