---
key: "E8-T18"
title: "Add deploy-prod: approval, gate check, alarm rollback, smoke"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T9", "E7-T19", "E7-T22", "E8-T14", "E8-T15", "E8-T16", "E8-T17"]
arch_refs: ["deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order"]
issue: {"repo":"Keshav0375/FinAdvisor","number":503,"id":7315816218,"node_id":"I_kwDOSfd6OM8AAAABtA5_Gg","url":"https://github.com/Keshav0375/FinAdvisor/issues/503"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
An approved `deploy-prod` run puts a build that passed the demo release gate into prod through `_deploy`, proves it with a smoke question, and rolls back by itself when the deploy is bad.

## Description
For: prod profile. The demo works without this ticket. Why (14.8): "**`_deploy`** ... is the one reusable workflow for every deploy after `env-up`. Callers: `deploy-prod` and `deploy-demo`." E7-T21 builds `_deploy`: the order one service per apply, the PRIMARY COMPLETED check, the release manifest, the schema image file and the rollback of changed services. Do not build these again. Deploy order (15.6): `jobs`, migrate, schema-check, `kong` + smoke check, `api` + smoke check, `worker`, SPA.

Build:
1. `.github/workflows/deploy-prod.yml`: `workflow_dispatch` only, inputs `manifest` and `scope` (same values as `_deploy`; `new` takes the run id of a green gate report, in the form E7-T21 defines). Its job calls `_deploy` with `env=prod`, the GitHub environment `prod` with a required reviewer, and the role `prod-deploy`. It stops unless the account id equals `prod_account_id` of `infra/accounts.json`.
2. Gate check, before promotion (E8-T17), prod only: the run id must be a successful `eval-run` run of this repository; its report artifact must have verdict pass and hold the `fa-api` and `fa-kong` digests and the git sha. Else fail.
3. Expand-only check, before `migrate`: `scripts/infra/check_expand_only.py`. Each Alembic migration added since the last migrated sha may only add (no drop, rename or type change in `upgrade`). The last migrated sha is the `prod-<sha>` tag of the digest in `releases/prod-schema.json` (ASSUMPTION). With no file (first deploy) the check passes.
4. Alarm rollback in `terraform/app/`, prod only: `deployment_configuration` alarms with rollback, from variable `rollback_alarm_names`. `api`: `fa-api-5xx`, `fa-ttft-p95`. `worker`: `fa-outbox-lag`. `kong`: `fa-llm-errors`. The circuit breaker stays (E8-T15).
5. Prod smoke check, in the smoke check step of `_deploy` (15.6, E7-T22): tenant `smoke` with a $5 monthly budget (ASSUMPTION) and its one Cognito user (job: E8-T20; first real run: E8-T21). Login: admin-initiated auth, the first method of `80-smoke` (ASSUMPTION), with the password from SSM. Grants of `prod-deploy` for it: `cognito-idp:AdminInitiateAuth` on the prod pool and `ssm:GetParameter` on that parameter (add to `terraform/bootstrap/`, applied from a laptop with the plan in the PR); the `edge` app client must allow `ADMIN_USER_PASSWORD_AUTH`. Ask one fixed question that the public corpus answers, with the run id in the text, so the answer cache cannot serve it. Pass = `citation` and `done`, not `degraded`, and a new ledger row, read by the `smoke-ledger-check` run-task by `turn_id` (tenant id from the user's token). Host: the CloudFront default domain until the cutover, then `app.`.
6. SPA in prod: E7-T21 builds the SPA step of `_deploy` (build for `new`, store `releases/spa/<sha>.zip`, sync, invalidate, reuse of the stored zip). Here, set it for `env=prod`: the zip is in the prod bootstrap bucket (the persist bucket, E8-T9) and the `VITE_COGNITO_*` values come from the prod `edge` outputs. Change one case: `current` with scope `spa` rebuilds the SPA from the manifest sha with the present `edge` outputs and replaces the zip of that sha. A run with scope `spa` only, before the first prod manifest exists, fails with a clear message and writes no manifest, also no partial one.
7. `docs/runbooks/deploy-prod.md`: first deploy (14.4.1), a normal deploy, `current` after a key rotation, rollback by hand (run `deploy-prod` with a manifest version id that passed before, never an old sha; order SPA, worker, api, kong, jobs), what stays (the migration), data damage (E8-T23).

Failure: a gate or expand-only failure stops before any change in prod data or services. A failed step or smoke check rolls back every service that the run changed (E7-T21). The first deploy has no older manifest: a failure only stops the job; DNS does not point to prod yet.

Out of scope: canary, blue/green, deploy on merge, promotion (E8-T17), tenants and users (E8-T20), the first full deploy (E8-T21), cutover (E8-T22), the forced bad image test (E7-T22, demo), the rollback drill (E8-T26).

## Acceptance criteria
- [ ] Given `actionlint`, then it passes, actions are pinned by SHA, the trigger is `workflow_dispatch` only, the deploy job has `environment: prod` and calls `_deploy` with `env: prod`, and no `terraform apply` is outside `_deploy` (`tests/infra/test_deploy_prod.py::test_workflow_shape`).
- [ ] Given a report with verdict fail, with a missing digest, or from a failed or other workflow, then the gate check fails before any prod write (`test_deploy_prod.py::test_gate`).
- [ ] Given a fixture migration with `op.drop_column`, a rename or a type change, then `check_expand_only.py` exits non-zero; with `op.add_column`, or with no schema file, it exits 0 (`test_deploy_prod.py::test_expand_only`).
- [ ] Given the prod plan JSON, then each service has alarm rollback with exactly the names of item 4; the demo plan has none (`tests/infra/test_app_prod_plan.py::test_alarm_rollback`).
- [ ] Given stubbed answers without `citation`, without `done`, `degraded`, or with no ledger row, then the smoke check fails; two runs send different question texts (`test_deploy_prod.py::test_smoke_check`).
- [ ] Given the real prod account after `infra-prod`, when `deploy-prod` runs with `manifest=new` and `scope=data`, then `aws ecr describe-images` shows the same two digests in demo and prod with the tag `prod-<sha>`, the signature verify step passes, `jobs`, migrate and schema-check pass and no manifest is written (run link in the PR).
- [ ] Given a stubbed `aws` CLI and `env=prod`, then the zip goes to the prod bootstrap bucket, and `current` with scope `spa` builds from the manifest sha and replaces the zip of that sha (`tests/infra/test_deploy_prod.py::test_prod_spa_zip`).
- [ ] Given no prod manifest, when `deploy-prod` runs with `scope=spa`, then it exits non-zero with a message that says to run the first deploy, and no manifest is written (`tests/infra/test_deploy_prod.py::test_spa_without_manifest`).
