---
key: "E8-T18"
title: "Add deploy-prod: approval, gate check, alarm rollback, smoke"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T9", "E7-T19", "E7-T21", "E7-T22", "E7-T23", "E8-T14", "E8-T15", "E8-T16", "E8-T17"]
arch_refs: ["deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order", "deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone"]
issue: {"repo":"Keshav0375/FinAdvisor","number":503,"id":7315816218,"node_id":"I_kwDOSfd6OM8AAAABtA5_Gg","url":"https://github.com/Keshav0375/FinAdvisor/issues/503"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
`deploy-prod` is built so that an approved run puts a build that passed the demo release gate into prod through `_deploy`, proves it with a smoke question, and rolls back by itself when the deploy is bad.

## Description
For: prod profile. The demo works without this ticket. Why (14.8): "**`_deploy`** ... is the one reusable workflow for every deploy after `env-up`. Callers: `deploy-prod` and `deploy-demo`." E7-T21 builds `_deploy`: the order one service per apply, the PRIMARY COMPLETED check, the release manifest, the schema image file and the rollback of changed services. Do not build these again. Deploy order (15.6): `jobs`, migrate, schema-check, `kong` + smoke check, `api` + smoke check, `worker`, SPA.

Build:
1. `.github/workflows/deploy-prod.yml`: `workflow_dispatch` only, inputs `manifest`, `scope` and `frontend_sha` (same values as `_deploy`; `frontend_sha` goes to `deploy-frontend.yml`; `new` takes the run id of a green gate report, in the form E7-T21 defines). It is the approved environment caller. It calls `deploy-backend.yml` (every scope but `spa`) and `deploy-frontend.yml` (scope `all` or `spa`), with `env=prod`; with `all` the frontend comes after the backend (15.6). Both go through `_deploy` (E7-T21, E7-T22). It runs no indexing and no evaluation. The GitHub environment `prod` has a required reviewer; the role is `prod-deploy`. GitHub does not allow `environment:` on a job with `uses:`, so each job that assumes `prod-deploy` declares `environment: prod`, in `deploy-prod.yml` or in the called workflow when `env=prod` (ASSUMPTION). It stops unless the account id equals `prod_account_id` of `infra/accounts.json`.
2. Gate check, before promotion (E8-T17), prod only (no gate report is required elsewhere: `env-up` and `deploy-demo` have no gate, and this ticket adds none): the run id must be a successful `eval-run` run of this repository; its report artifact must have verdict pass and hold the `fa-api` and `fa-kong` digests and the git sha. Else fail.
3. Expand-only check, before `migrate`: `scripts/infra/check_expand_only.py`. Each Alembic migration added since the last migrated sha may only add (no drop, rename or type change in `upgrade`). The last migrated sha is the `prod-<sha>` tag of the digest in `releases/prod-schema.json` (ASSUMPTION). With no file (first deploy) the check passes.
4. Alarm rollback in `terraform/app/`, prod only: `deployment_configuration` alarms with rollback, from variable `rollback_alarm_names`. `api`: `fa-api-5xx`, `fa-ttft-p95`. `worker`: `fa-outbox-lag`. `kong`: `fa-llm-errors`. The circuit breaker stays (E8-T15).
5. Prod smoke check, in the smoke check step of `_deploy` (15.6, E7-T23): tenant `smoke` with a $5 monthly budget (ASSUMPTION) and its one Cognito user (job: E8-T20; first real run: E9-T7). Login: admin-initiated auth, the first method of `80-smoke` (ASSUMPTION), with the password from SSM. Grants of `prod-deploy` for it: `cognito-idp:AdminInitiateAuth` on the prod pool and `ssm:GetParameter` on that parameter (add to `terraform/bootstrap/`; the apply from a laptop is a live step, E9-T7); the `edge` app client must allow `ADMIN_USER_PASSWORD_AUTH`. Ask one fixed question that the public corpus answers, with the run id in the text, so the answer cache cannot serve it. Pass = `citation` and `done`, not `degraded`, and a new ledger row, read by the `smoke-ledger-check` run-task by `turn_id` (tenant id from the user's token). Host: the CloudFront default domain until the cutover, then `app.`.
6. SPA in prod: E7-T22 builds the SPA step of `_deploy` (read the stored `releases/spa/<sha>.zip`, check its SHA-256, sync, invalidate; it never builds). Here, set it for `env=prod`: the zip is in the prod bootstrap bucket (the persist bucket, E8-T9). For `new`, if the prod bucket has no zip of `frontend_sha`, copy it from the demo bootstrap bucket (name from the GitHub variable `DEMO_BUCKET` of environment `prod`, ASSUMPTION) and stop before any upload when the SHA-256 differs (15.3, 17.11). The zip holds no environment value (ADR-078): the step writes `config.json` at deploy, from the prod `edge` outputs, never cached (E3-T4). `current` with scope `spa` takes the stored zip of the manifest sha and writes `config.json` again from the present `edge` outputs. A run with scope `spa` only, before the first prod manifest exists, fails with a clear message and writes no manifest, also no partial one.
7. The runbook `docs/runbooks/deploy-prod.md` is written by E8-T20.

Failure: a gate or expand-only failure stops before any change in prod data or services. A failed step or smoke check rolls back every object that the failed side changed; backend and frontend each have their own rollback (ADR-078, E7-T21, E7-T22). The first deploy has no older manifest: a failure only stops the job; DNS does not point to prod yet.

Out of scope: canary, blue/green, deploy on merge, promotion (E8-T17), tenants and users and the runbook (E8-T20), indexing, evaluation, cutover (E8-T21), the forced bad image test (code E7-T23, live run E9-T5). Live run: E9-T7 (first deploy, bootstrap apply), E9-T11 (rollback drill).

## Tests
- Unit: `tests/infra/test_deploy_prod.py` (`test_workflow_shape`, `test_gate`, `test_expand_only`, `test_smoke_check`, `test_scope_data`, `test_prod_spa_zip`, `test_prod_zip_copy`, `test_spa_without_manifest`, `test_gate_prod_only`).
- Integration: none. The new code reads files and calls only AWS APIs (ECR, ECS, S3, Cognito), which the stubbed CLI covers. The ledger read of the smoke check has its integration test in E7-T23.
- Plan / workflow: `tests/infra/test_app_prod_plan.py` (`test_alarm_rollback`), `tests/infra/test_bootstrap_prod_plan.py` (`test_smoke_grants`), `tests/infra/test_edge_prod_plan.py` (`test_admin_password_auth`).

## Acceptance criteria
- [ ] Given `actionlint`, then it passes, actions are pinned by SHA, the trigger is `workflow_dispatch` only, it calls `deploy-backend.yml` and `deploy-frontend.yml` with `env: prod` by scope as in item 1, it has the inputs `manifest`, `scope` and `frontend_sha` and passes `frontend_sha` to the frontend call, every job that assumes `prod-deploy` has `environment: prod`, no job calls `index.yml`, `eval-run.yml` or an ingest task, and no `terraform apply` is outside `_deploy` (`tests/infra/test_deploy_prod.py::test_workflow_shape`).
- [ ] Given a report with verdict fail, with a missing digest, or from a failed or other workflow, then the gate check fails before any prod write (`test_deploy_prod.py::test_gate`).
- [ ] Given `env-up.yml`, `deploy-demo.yml` and a stubbed `_deploy` run with `env=demo`, then no gate report is read or required; only the prod path runs the gate check (`tests/infra/test_deploy_prod.py::test_gate_prod_only`).
- [ ] Given a fixture migration with `op.drop_column`, a rename or a type change, then `check_expand_only.py` exits non-zero; with `op.add_column`, or with no schema file, it exits 0 (`test_deploy_prod.py::test_expand_only`).
- [ ] Given the prod plan JSON, then each service has alarm rollback with exactly the names of item 4; the demo plan has none (`tests/infra/test_app_prod_plan.py::test_alarm_rollback`).
- [ ] Given stubbed answers without `citation`, without `done`, `degraded`, or with no ledger row, then the smoke check fails; two runs send different question texts (`test_deploy_prod.py::test_smoke_check`).
- [ ] Given a stubbed `aws` and `terraform` and `scope=data`, then both image digests of the report are copied to prod ECR with the tag `prod-<sha>` and the signature verify passes before any apply, then `jobs`, migrate and schema-check run in that order and no manifest is written; a failed verify stops before any apply (`tests/infra/test_deploy_prod.py::test_scope_data`).
- [ ] Given the prod plan JSON, then `prod-deploy` has `cognito-idp:AdminInitiateAuth` on the prod pool only and `ssm:GetParameter` on the smoke password parameter, and the `edge` app client allows `ADMIN_USER_PASSWORD_AUTH` (`tests/infra/test_bootstrap_prod_plan.py::test_smoke_grants`, `tests/infra/test_edge_prod_plan.py::test_admin_password_auth`).
- [ ] Given a stubbed `aws` CLI and `env=prod`, then the zip goes to the prod bootstrap bucket, `config.json` holds the prod `edge` values, and `current` with scope `spa` uses the stored zip of the manifest sha with no build and writes `config.json` again (`tests/infra/test_deploy_prod.py::test_prod_spa_zip`).
- [ ] Given a stubbed `aws` CLI and no zip in the prod bucket, then the step copies it from the demo bucket with no build, and a different SHA-256 stops before any upload (`tests/infra/test_deploy_prod.py::test_prod_zip_copy`).
- [ ] Given no prod manifest, when `deploy-prod` runs with `scope=spa`, then it exits non-zero with a message that says to run the first deploy, and no manifest is written (`tests/infra/test_deploy_prod.py::test_spa_without_manifest`).
