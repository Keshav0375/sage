---
key: "E7-T18"
title: "Add _deploy and deploy-demo with per-object rollback"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T11", "E7-T12", "E7-T13", "E7-T15", "E7-T16"]
arch_refs: ["deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":371,"id":7043450078,"node_id":"I_kwDOSfd6OM8AAAABo9KE3g","url":"https://github.com/Keshav0375/FinAdvisor/issues/371"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the reusable `_deploy` workflow and its demo caller `deploy-demo`: one service per apply in a fixed order, a smoke check, automatic rollback to the last good manifest, and rollback by hand.

## Description
Why ([14.8](../../../arch/deep-dive/14-delivery-workflows.md#148-release-and-rollback)): "`_deploy` ... is the one reusable workflow for every deploy after `env-up`. Callers: `deploy-prod` and `deploy-demo`." Order and limits: [15.6](../../../arch/deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits). Digest ownership: [16.3](../../../arch/deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest). Terraform owns the task definition and the service; the workflow only supplies the digest. No `ignore_changes`, no hand registration.

Build:
1. `.github/workflows/_deploy.yml` (`workflow_call`; role of the caller; one run per env at a time). Inputs:
   - `env`: the target environment.
   - `manifest`: `new:<run id>` (ASSUMPTION on the form), `current`, or a version id of `releases/<env>.json`. `new` reads the digests and git sha from the artifact of that run. In `prod` it must be a gate report with verdict pass. In the demo it may be the `images.json` of a `20-build-images` run (ASSUMPTION). `current` makes new revisions with the same images, for a key rotation (ASSUMPTION: `terraform apply -replace` on the task definition). A version id is a rollback by hand; only a manifest that passed before exists as a version.
   - `scope`: `all`, `data` (`jobs`, migrate, schema-check; writes no manifest), `kong`, `api`, `worker` or `spa`. One service or `spa` changes only that object (ASSUMPTION: no `jobs`, no migrate).
2. Order for `all`: `jobs` apply, `migrate`, `schema-check`, `kong` + smoke check, `api` + smoke check, `worker`, SPA (copy the zip of the sha, invalidate `index.html`). With `manifest=new`, `_deploy` first builds the SPA from the certified git sha with the `VITE_*` values of this env and stores `releases/spa/<sha>.zip` (path of E7-T11) before the upload. A version id reads the stored zip. One `app` apply changes one service: it overrides only that image variable; services already done keep the new value; the others keep the manifest value. `_deploy` passes `cognito_app_client_id` (the `edge` output) to every `jobs` and `app` apply. A service passes only when its PRIMARY deployment is COMPLETED with the revision of this apply.
3. No manifest (first deploy): the first `app` apply makes all three services and the smoke check runs once, after it (ASSUMPTION). A failure stops the job.
4. Schema image file `releases/<env>-schema.json` (demo: bootstrap bucket under the env id). After `migrate` passes, write the `fa-api` digest to it; add the same step to `40-migrate-seed` of `env-up`. `jobs` reads it. In a `new` run, and when the file does not exist, the schema image is the new `fa-api` digest. `current` and a version id read the file. So `migrate` and `schema-check` stay on the image of the last migration, also in a rollback.
5. Rollback on a failed step: roll back every service this run changed, one per apply, in the order SPA, `worker`, `api`, `kong`, then the `jobs` definitions (ASSUMPTION: last), to the last good manifest. The migration stays (expand-only). After a pass, write the new manifest with `scripts/infra/manifest.py` (E7-T11).
6. Smoke check, `scripts/smoke/deploy_check.py` (reuses the login and SSE code of E7-T15): in the demo, the seeded demo firm user. One fixed question through CloudFront that holds the run id and the step name, so the answer cache cannot serve it. It needs a `citation` and `done`, not `degraded`, and a new ledger row. The row is checked by the `smoke-ledger-check` run-task (definition in `jobs`, E7-T8), by `turn_id`, as `fa_app`, with the tenant of the smoke user (ASSUMPTION). Build its command `backend/src/ops/smoke_ledger_check.py` (name ASSUMPTION); it only reads.
7. `.github/workflows/deploy-demo.yml` (dispatch; inputs `env_id`, `manifest`, `scope`; role `env-admin`). It is only for the rollback test and the launch drill. It writes the demo manifest in the bootstrap bucket.
8. `docs/runbooks/release-and-rollback.md`: the table of [15.5](../../../arch/deep-dive/15-images-and-rollback.md#155-rollback-per-object); rollback by version id; secret rollback (revert the SSM parameter name in git and apply, within the 7-day window); key rotation (new `v2` parameter, then `_deploy` with `current`; for the consumer key `KONG_LLM_API_KEY`, Kong accepts both keys first, then the callers change; then remove `v1` and revoke the old key; a leaked key is revoked at once).

Out of scope: image promotion, signing and verify (E8-T15); `deploy-prod`, approval, expand-only check and alarm rollback (E8-T16); SNS alarms (E8); index, database restore and prompt rollback.

## Acceptance criteria
- [ ] Given `actionlint` over `_deploy.yml` and `deploy-demo.yml`, then exit 0; `_deploy` has exactly the inputs `env`, `manifest`, `scope`, and only `workflow_call` (`tests/ci/test_deploy_workflows.py::test_shape`).
- [ ] Given each `scope` value and a stubbed `terraform` and `aws`, then the applied objects and their order match items 1-2, `data` writes no manifest, one service or `spa` runs no `jobs` and no migrate, and every `jobs` and `app` apply gets `cognito_app_client_id` from the `edge` output (`tests/infra/test_deploy.py::test_scope_and_order`).
- [ ] Given a run where the `api` step fails after `kong` passed, then `api` and `kong` are applied from the last good manifest in that order, then `jobs`; `worker` and SPA are not touched, and no manifest is written (`tests/infra/test_deploy.py::test_rollback_changed_only`).
- [ ] Given a service whose PRIMARY deployment is COMPLETED with an older revision (ECS rolled back), then the step fails (`tests/infra/test_deploy.py::test_auto_rollback_is_red`).
- [ ] Given no manifest, then one `app` apply makes all three services and one smoke check runs (`test_deploy.py::test_first_deploy`).
- [ ] Given a failed `migrate`, `current`, or a version id, then `jobs` gets the digest of the schema image file; given `new` or no file, it gets the new `fa-api` digest (`tests/infra/test_deploy.py::test_schema_image`).
- [ ] Given `env=prod` and a `new` report with verdict fail, or a version id that does not exist, then the run exits non-zero before any apply (`test_deploy.py::test_bad_manifest_noop`).
- [ ] Given recorded runs with no `citation`, with `degraded`, or with no ledger row for the `turn_id`, then the smoke check fails (`tests/smoke/test_deploy_check.py::test_fail_cases`).
- [ ] Given two smoke questions that differ only in run id or step name, then their answer-cache keys differ after redaction and normalising (`backend/tests/test_smoke_cache_key.py::test_run_id_changes_key`).
- [ ] Given a migrated database with one ledger row, when `smoke_ledger_check` runs as `fa_app`, then it exits 0 for that `turn_id` and non-zero for an unknown one (`backend/tests/integration/test_smoke_ledger_check.py::test_row_found`).
- [ ] Given a built env, when `gh workflow run deploy-demo.yml -f env_id=<id> -f manifest=new:<run id of a bad api image> -f scope=all`, then the run is red, `aws ecs describe-services` shows each service on the last good digest, `terraform plan` of `app` and `jobs` shows no changes, and `/v1/me` without a token returns 401. The PR records what `terraform plan` showed right after the automatic ECS rollback (provider behaviour is UNCONFIRMED) and the rollback time.
- [ ] Given that env after two good deploys, then `aws ecs list-task-definitions --status ACTIVE` still lists the older revisions (`skip_destroy`); after `env-down` it lists none for the env (output in the PR).
- [ ] Given `deploy-demo` with `manifest=<earlier version id>`, then the services run the digests of that version; with `manifest=current` each service has a new revision with the same digests (`aws ecs describe-task-definition` output in the PR).
- [ ] Given a reverted SSM parameter name in git, then `terraform plan` shows new task definition revisions that read the old name, and after `_deploy` the smoke check passes (demo drill, output in the PR).
- [ ] Given `manifest=new`, then the SPA is built from the certified sha with this env's `VITE_*` values and `releases/spa/<sha>.zip` is stored before the upload; given a version id, there is no build and the stored zip is read (`tests/infra/test_deploy.py::test_spa_build_and_reuse`).
- [ ] Given a stubbed failure at `kong`, then only `kong` gets its previous digest back, then `jobs` (`tests/infra/test_deploy.py::test_rollback_at_kong`).
- [ ] Given a stubbed failure at `worker`, then `worker`, `api`, `kong`, `jobs` get their previous digests back in that order of 15.6 (`tests/infra/test_deploy.py::test_rollback_at_worker`).
- [ ] Given a stubbed failure at the SPA step, then the previous zip is uploaded and `index.html` invalidated, then `worker`, `api`, `kong`, `jobs` get their previous digests back (`tests/infra/test_deploy.py::test_rollback_at_spa`).
