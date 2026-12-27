---
key: "E7-T21"
title: "Add _deploy and deploy-demo with rollback per object"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T13", "E7-T14", "E7-T15", "E7-T16", "E7-T18", "E7-T19"]
arch_refs: ["deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order", "decision-logs.md#adr-077-everything-as-code"]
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
2. Order for `all`: `jobs` apply, `migrate`, `schema-check`, `kong` + smoke check, `api` + smoke check, `worker`, SPA (copy the zip of the sha, invalidate `index.html`). Demo: there is no `worker` service. The `worker` step (and scope `worker`) applies `app` with `worker_image` and checks the PRIMARY deployment of the `api` service (ASSUMPTION). With `manifest=new`, `_deploy` first builds the SPA from the certified git sha with the `VITE_*` values of this env and stores `releases/spa/<sha>.zip` (path of E7-T13) before the upload. A version id reads the stored zip. One `app` apply changes one service: it overrides only that image variable; services already done keep the new value; the others keep the manifest value. `_deploy` passes `cognito_app_client_id` (the `edge` output) to every `jobs` and `app` apply. A service passes only when its PRIMARY deployment is COMPLETED with the revision of this apply. `_deploy` passes `TF_VAR_rate_limit_user_per_min` to every `app` apply, as `60-backend` does (E7-T19).
3. No manifest (first deploy): the first `app` apply makes all services of the profile (demo: two, `api` and `kong`) and the smoke check runs once, after it (ASSUMPTION). A failure stops the job.
4. Schema image file `releases/<env>-schema.json` (demo: bootstrap bucket under the env id). After `migrate` passes, write the `fa-api` digest to it; add the same step to `40-migrate-seed` of `env-up`. `jobs` reads it. In a `new` run, and when the file does not exist, the schema image is the new `fa-api` digest. `current` and a version id read the file. So `migrate` and `schema-check` stay on the image of the last migration, also in a rollback.
5. Rollback on a failed step: roll back every service this run changed, one per apply, in the order SPA, `worker`, `api`, `kong`, then the `jobs` definitions (ASSUMPTION: last), to the last good manifest. The migration stays (expand-only). After a pass, write the new manifest with `scripts/infra/manifest.py` (E7-T14).
6. Smoke step of `_deploy`: a hook that runs `scripts/smoke/deploy_check.py`. Here a first version only: the target group of the service is healthy and `GET /v1/me` without a token returns 401 (ASSUMPTION, as the first `80-smoke`). E7-T22 replaces its body.
7. `.github/workflows/deploy-demo.yml` (dispatch; inputs `env_id`, `manifest`, `scope`; role `env-admin`). It is only for the rollback test and the launch drill. It writes the demo manifest in the bootstrap bucket.
8. `docs/runbooks/release-and-rollback.md`: the table of [15.5](../../../arch/deep-dive/15-images-and-rollback.md#155-rollback-per-object); rollback by version id; secret rollback (set `secret_current` back in git, apply `core`, then `_deploy` with `current`, within the 7-day window); key rotation (add `v2` to `secret_versions` with its own `TF_VAR` value, set `secret_current`, apply `core` with `30-infra`, then `_deploy` with `current`; after the 7-day rollback window remove `v1` and revoke the old key; a leaked key is revoked at once). For the consumer key `KONG_LLM_API_KEY`, Kong must accept both keys while the callers change: (1) set `KONG_LLM_API_KEY_NEXT` to the new key and deploy; (2) add `v2` with the new key, set `secret_current`, set `KONG_LLM_API_KEY_NEXT` to the old key (the two values must differ) and deploy; (3) after the 7-day window, unset `KONG_LLM_API_KEY_NEXT`, remove `v1` and deploy. Run `_deploy` right after `30-infra`: until then a restarted `kong` task cannot read the removed parameters. A new `secret_current` changes `api` and `kong` in the same `app` apply. This is safe while the running `kong` tasks accept both keys (step 1). Each "deploy" here is `30-infra`, then `_deploy` with `current`. To roll back the consumer key: set `KONG_LLM_API_KEY_NEXT` to the new key and set `secret_current` back to `v1` in the same change, then `30-infra` and `_deploy` with `current`. Kong then accepts both keys while the callers go back.

Out of scope: the question check, `smoke_ledger_check` and the live rollback drill (E7-T22); image promotion, signing and verify (E8-T17); `deploy-prod`, approval, expand-only check and alarm rollback (E8-T18); SNS alarms (E8); index, database restore and prompt rollback.

## Acceptance criteria
- [ ] Given `actionlint` over `_deploy.yml` and `deploy-demo.yml`, then exit 0; `_deploy` has exactly the inputs `env`, `manifest`, `scope`, and only `workflow_call` (`tests/ci/test_deploy_workflows.py::test_shape`).
- [ ] Given each `scope` value and a stubbed `terraform` and `aws`, then the applied objects and their order match items 1-2, `data` writes no manifest, one service or `spa` runs no `jobs` and no migrate, and every `jobs` and `app` apply gets `cognito_app_client_id` from the `edge` output (`tests/infra/test_deploy.py::test_scope_and_order`).
- [ ] Given a run where the `api` step fails after `kong` passed, then `api` and `kong` are applied from the last good manifest in that order, then `jobs`; `worker` and SPA are not touched, and no manifest is written (`tests/infra/test_deploy.py::test_rollback_changed_only`).
- [ ] Given a service whose PRIMARY deployment is COMPLETED with an older revision (ECS rolled back), then the step fails (`tests/infra/test_deploy.py::test_auto_rollback_is_red`).
- [ ] Given no manifest, then one `app` apply makes all services of the profile and one smoke check runs (`test_deploy.py::test_first_deploy`).
- [ ] Given a failed `migrate`, `current`, or a version id, then `jobs` gets the digest of the schema image file; given `new` or no file, it gets the new `fa-api` digest (`tests/infra/test_deploy.py::test_schema_image`).
- [ ] Given `env=prod` and a `new` report with verdict fail, or a version id that does not exist, then the run exits non-zero before any apply (`test_deploy.py::test_bad_manifest_noop`).
- [ ] Given `manifest=new`, then the SPA is built from the certified sha with this env's `VITE_*` values and `releases/spa/<sha>.zip` is stored before the upload; given a version id, there is no build and the stored zip is read (`tests/infra/test_deploy.py::test_spa_build_and_reuse`).
- [ ] Given a stubbed failure at `kong`, then only `kong` gets its previous digest back, then `jobs` (`tests/infra/test_deploy.py::test_rollback_at_kong`).
- [ ] Given a stubbed failure at `worker`, then `worker`, `api`, `kong`, `jobs` get their previous digests back in that order of 15.6 (`tests/infra/test_deploy.py::test_rollback_at_worker`).
- [ ] Given a stubbed failure at the SPA step, then the previous zip is uploaded and `index.html` invalidated, then `worker`, `api`, `kong`, `jobs` get their previous digests back (`tests/infra/test_deploy.py::test_rollback_at_spa`).
- [ ] Given `env=demo` and `scope=all`, then no ECS call names a `worker` service (`tests/infra/test_deploy.py::test_demo_worker_in_api_task`).
- [ ] Given `docs/runbooks/release-and-rollback.md`, then it has one row per object of 15.5, Terraform included (`tests/ci/test_deploy_workflows.py::test_runbook_rows`).
