---
key: "E7-T15"
title: "Add the Cognito demo users and the release manifest"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E7-T13", "E7-T14"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep"]
issue: {"repo":"Keshav0375/FinAdvisor","number":490,"id":7315806460,"node_id":"I_kwDOSfd6OM8AAAABtA5Y_A","url":"https://github.com/Keshav0375/FinAdvisor/issues/490"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the Cognito demo users to `jobs seed` and write the demo release manifest at the end of `env-up`.

## Description
Why ([14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052)): every later apply reads the image digests from the release manifest, and the seeded `users` rows of the demo need Cognito users to log in.

Build:
1. `scripts/infra/manifest.py`: the release manifest is `releases/<env_id>.json` in the versioned bootstrap bucket, with two parts (16.3): images (the digests of `kong`, `api`, `worker`, and `api.git_sha`) and `spa` (`git_sha`, `sha256` of the zip, from `images.json`), nothing else. `spa_previous` is empty on a first write. A later change of `write-manifest` keeps fields that are already in the file. `write-manifest` writes it, then sets registry status `up`. Every later apply reads the digests from it. In `env-up`, the job `write-manifest` (E7-T14) today only sets registry status `up`; add the manifest write before that.
2. Demo Cognito users: `backend/scripts/demo_cognito_users.py`, run by the `seed` task with its role. Extend `jobs seed` in `backend/src/entrypoint.py` (E7-T13): it runs the E4-T10 seed command, then this script; a failure of either exits non-zero. The script's calls are (`AdminCreateUser`, `AdminSetUserPassword`, `AdminGetUser`). Also add `COPY backend/scripts/ ./scripts/` in the runtime stage of `backend/Dockerfile` (the build context is the repository root, E4-T9). It creates one Cognito user per seeded `users` row (E4-T10), sets `custom:tenant_id` and `custom:role`, sets the password from SSM, and stores the `sub` in `users.idp_sub`. Synthetic `example.com` emails. ASSUMPTION: it also creates one user in the `eval` tenant, because `eval-run` logs in as one (13.1); if E4-T10 seeds no `eval` user, the script inserts that `users` row first (as `fa_owner`).
3. CI: add `moto` with an exact pinned version to the pytest install of the `iac` job in `.github/workflows/ci-infra.yml` (E7-T3); `tests/infra/test_manifest.py` is the first `tests/infra` test that imports it.

Out of scope: `env-up` (E7-T14) and the base `jobs seed` (E7-T13), destroy (E7-T17), smoke checks (E7-T23), `eval-run` (E7-T19), `_deploy` and rollback (E7-T21, E7-T22).

live run: E9-T2 (`env-up`, manifest), E9-T5 (forced failure).

## Tests
- Unit: `backend/tests/test_entrypoint.py`
- Integration: `backend/tests/integration/test_demo_cognito_users.py` (real Postgres, stubbed Cognito)
- Plan / workflow: `tests/infra/test_manifest.py` (moto S3), `tests/infra/test_workflows.py`, `tests/compose/check_compose.sh`, `tests/ci/test_ci_workflow.py`

## Acceptance criteria
- [ ] Given the three digests, the git sha and the zip SHA-256, then `manifest.py` writes exactly `kong`, `api`, `worker`, `api.git_sha`, `spa.git_sha` and `spa.sha256` to `releases/<env_id>.json` (`tests/infra/test_manifest.py::test_shape`).
- [ ] Given a stubbed Cognito and a seeded database, when the script runs twice, then each `users` row has one Cognito user, both custom attributes and its `sub` in `idp_sub`, and the second run adds nothing (`backend/tests/integration/test_demo_cognito_users.py::test_idempotent`).
- [ ] Given moto S3, when `write-manifest` runs, then `get-object` returns `releases/<env_id>.json` with those six values (`tests/infra/test_manifest.py::test_write_object`).
- [ ] Given a stubbed `aws` CLI, then the job `write-manifest` of `env-up.yml` writes the manifest before it sets registry status `up`, and a failed manifest write leaves the status not `up` (`tests/infra/test_workflows.py::test_write_manifest_step`).
- [ ] Given `env-up.yml`, then `write-manifest` needs every earlier job and has no `always()` or `failure()` condition, so a failed job writes no manifest (`tests/infra/test_workflows.py::test_no_manifest_after_failure`).
- [ ] Given `jobs seed`, then the E4-T10 seed runs before the Cognito script, and a failed seed skips the script (`backend/tests/test_entrypoint.py::test_jobs_seed_then_cognito`).
- [ ] Given a seeded database, when the script runs, then the `eval` tenant has exactly one `users` row with its Cognito `sub` (`backend/tests/integration/test_demo_cognito_users.py::test_eval_user_row`).
- [ ] Given the built `fa-api` image, then `scripts/demo_cognito_users.py` is in its work directory (`tests/compose/check_compose.sh`).
- [ ] Given `ci-infra.yml`, then the install of the `iac` job has `moto` at an exact version (`tests/ci/test_ci_workflow.py::test_iac_installs_moto`).
