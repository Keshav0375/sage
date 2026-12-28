---
key: "E7-T22"
title: "Add the frontend deploy, its rollback and the contract check"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T21", "E3-T2"]
arch_refs: ["deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone", "deep-dive/17-frontend.md#1710-configjson-build-once-cache-rules", "deep-dive/17-frontend.md#174-api-contract", "deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "decision-logs.md#adr-078-frontend-and-backend-are-two-separate-systems", "decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules"]
issue: {"repo":"Keshav0375/FinAdvisor","number":524,"id":7324016571,"node_id":"I_kwDOSfd6OM8AAAABtIufuw","url":"https://github.com/Keshav0375/FinAdvisor/issues/524"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Put the frontend deploy on `_deploy` with its own rollback, add scope `all` to `deploy-demo`, and stop any backend or frontend deploy that breaks the API contract.

## Description
Why ([17.11](../../../arch/deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone), ADR-078): each side deploys and rolls back alone; "Rollback does not touch the frontend" holds for the backend, and the frontend rollback does not touch the backend. [14.8](../../../arch/deep-dive/14-delivery-workflows.md#148-release-and-rollback): `_deploy` is the one reusable workflow for every deploy; each run deploys one side only and changes only its part of the manifest. E7-T21 built `_deploy.yml` (`workflow_call`; inputs `env`, `manifest` = `new:<run id>`, `current` or a version id of `releases/<env>.json`, and `scope`; group `deploy-<env>`), `deploy-backend.yml` on it, `deploy-demo.yml`, the images part of the manifest, the backend rollback and the gate check for the backend.

Build:
1. Extend `.github/workflows/_deploy.yml` (E7-T21): add the input `frontend_sha`: scope `spa` only (and `all` of the callers): the git sha of the frontend zip; default = the sha of the report or image build of `new`. It allows a frontend-only release of a newer commit (17.11). `deploy-frontend.yml` and `deploy-demo.yml` take it too. Add the scope `spa`: it changes only the frontend (ASSUMPTION: no `jobs`, no migrate). `_deploy` then has exactly the inputs `env`, `manifest`, `scope`, `frontend_sha`. `_deploy` still has no `all`: scope `all` exists only in `deploy-prod` and `deploy-demo`, which call `deploy-backend`, then `deploy-frontend`. A failed backend deploy stops before the frontend.
2. Move `.github/workflows/deploy-frontend.yml` (first version: E7-T14; do not create it again) onto `_deploy`. It keeps dispatch and `workflow_call`, takes `frontend_sha` and passes scope `spa`. Each side deploys alone and rolls back alone. Edit `env-up.yml` so that it passes `env`, `manifest=new:<run id of _build.yml>` and scope `spa` to it. Neither it nor `_deploy` or `deploy-demo` calls `index.yml` or `eval-run.yml`.
3. Frontend steps in `_deploy` (17.10, 17.11): the frontend is built once per sha (`_build.yml`, E7-T13); `_deploy` never builds it and sets no `VITE_*` value. The first job of `deploy-frontend.yml` gets the zip from `_build.yml` (inputs `zip_only` and `sha` = `frontend_sha`) when the zip of that sha does not exist; it does not build again when it exists (in the demo account; prod copies the zip and compares the SHA-256, 17.11). Read `releases/spa/<sha>.zip` (path of E7-T13) and check its SHA-256 against the manifest; upload `/assets/*` (old files stay); write `config.json` with the values of this env (`environment`, `apiBasePath`, Cognito `domain` and `clientId` from the Terraform outputs of `edge` and `core`, `release`), then `index.html` last; invalidate these two paths. Cache headers as in the table of 17.10. Rollback of the frontend: the same steps with the older manifest version.
4. `deploy-demo.yml` (E7-T21): add the input `frontend_sha`, the scope `spa` (calls `deploy-frontend.yml`) and scope `all` (calls the backend, then the frontend).
5. Manifest `spa` part: `spa` (`git_sha`, `sha256`) with `spa_previous`, apart from the images part; a run changes only its part (16.3). If `scripts/infra/manifest.py` has no `spa` part yet, add it here. After a pass, write the new manifest.
6. Rollback: a failed frontend deploy rolls back the frontend only, to the last good manifest. One side never rolls back the other. A rollback by hand is `deploy-frontend` with a version id. After a rollback `spa_previous` is empty (17.11). With no manifest or no `spa` part, a failed frontend smoke check only fails the job.
7. Smoke hook for `spa`, in the smoke step of `_deploy` (`scripts/smoke/deploy_check.py`): for `spa` the hook checks the five points of 17.11: `/` and a deep link give the new `index.html`; `config.json` shows the new release; the headers of 17.9 are there; a missing asset is not 200; `GET /v1/me` without a token gives a JSON 401.
8. Add to `docs/runbooks/release-and-rollback.md` (E7-T21): SPA rollback: `deploy-frontend` with an older manifest version writes the old `index.html` and `config.json` again; hashed files are still there; about 5 min (ESTIMATE); cannot undo: open browser tabs.
9. Contract check, before the gate check and any apply or upload, for both sides. This ticket owns the contract check of 17.4 (rule 4). First that check, also for a rollback: `scripts/infra/contract_check.py` (name ASSUMPTION) reads `git show <sha>:docs/contracts/openapi.json`. Backend deploy: the new contract breaks neither the live nor the previous frontend's contract. Frontend deploy: the contract of the live api has all that the new frontend's contract has. It stops with a clear message: a frontend deploy that needs an api addition that is not live stops; a backend deploy that breaks the live or the previous frontend stops. `<sha>` is `api.git_sha` or `spa.git_sha` of the manifest. The backend deploy writes the manifest field `api.git_sha` when `api` is applied (not on a `kong`-only or `worker`-only run). First deploy without a manifest: the check compares the two contracts of the same run.
10. Gate for the frontend: a prod frontend deploy refuses without a green gate report, before any upload. `env-up` and `deploy-demo` have no gate. `current` and a version id count as passed (ASSUMPTION). In prod, for the frontend, the report of an older commit counts when `git diff` between that commit and the frontend commit (`frontend_sha`) changes only files under `frontend/` (ASSUMPTION), and `frontend-gate` must be green on the frontend commit.

Out of scope: the backend deploy order and rollback (E7-T21); the question check (E7-T23); `deploy-prod` and the prod SPA settings (E8-T18); the local contract check of pull requests (E3-T2). Live run: E9-T5.

## Tests
- Unit: `tests/infra/test_contract_check.py`
- Integration: `tests/infra/test_deploy.py` (stubbed `terraform` and `aws`, S3 manifest and zip objects; includes `test_env_up_needs_no_gate` for `scope=spa`)
- Plan / workflow: `tests/ci/test_deploy_workflows.py`, `tests/ci/test_workflow_rules.py`

## Acceptance criteria
- [ ] Given `actionlint` over `_deploy.yml`, `deploy-frontend.yml` and `deploy-demo.yml`, then exit 0; `_deploy` has exactly the inputs `env`, `manifest`, `scope`, `frontend_sha`; `deploy-frontend.yml` calls it and does not use the group `deploy-<env>` (`tests/ci/test_deploy_workflows.py::test_shape`).
- [ ] Given `scope=spa` and a stubbed `terraform` and `aws`, then no `jobs` apply and no migrate runs (`tests/infra/test_deploy.py::test_scope_and_order`).
- [ ] Given `scope=spa`, then nothing is built and no `VITE_*` value is set: `releases/spa/<sha>.zip` is read and its SHA-256 checked (a wrong one stops before any upload), `/assets/*` go up first, `config.json` with this env's values next, `index.html` last, only the last two are invalidated, and no ECS or `terraform apply` call runs; given a version id, the stored zip of that version is read (`tests/infra/test_deploy.py::test_spa_build_and_reuse`).
- [ ] Given a stubbed failure at the SPA step or its smoke check, then the previous `index.html` and `config.json` are written and invalidated, and no backend service or `jobs` definition changes (`tests/infra/test_deploy.py::test_rollback_at_spa`).
- [ ] Given a rollback, then `spa_previous` is empty; given no `spa` part and a failed smoke check, then nothing is rolled back and the run is red (`tests/infra/test_deploy.py::test_spa_rollback_edges`).
- [ ] Given `env=prod` and no green gate report for the sha, then `deploy-frontend` exits non-zero before any upload (`tests/infra/test_deploy.py::test_no_gate_report_refused`).
- [ ] Given `env=prod` and a gate report of an older commit, then a frontend deploy with a newer `frontend_sha` passes when only `frontend/` files differ and `frontend-gate` is green, and is refused when another file differs or the gate is not green (`tests/infra/test_deploy.py::test_frontend_older_report`).
- [ ] Given contract fixtures, then a backend contract that breaks the live or the previous frontend, or a frontend that needs a route the live api lacks, fails with a clear message; an added optional field passes (`tests/infra/test_contract_check.py::test_each_side`). The check runs before the gate check and before any apply, also for a version id (`tests/infra/test_deploy.py::test_contract_check_first`).
- [ ] Given a `spa` run, then only `spa` and `spa_previous` of the manifest change; given a backend run, they stay; scope `all` of `deploy-demo` calls `deploy-backend`, then `deploy-frontend`, and a failed backend stops the frontend (`tests/infra/test_deploy.py::test_manifest_parts`, `tests/ci/test_deploy_workflows.py::test_demo_all_order`).
- [ ] Given a stubbed `spa` deploy where one of the five points of item 7 is wrong, then the step fails (`tests/infra/test_deploy.py::test_spa_smoke_points`).
- [ ] Given `env=demo`, `scope=spa` and no gate report, then the frontend deploy runs (`tests/infra/test_deploy.py::test_env_up_needs_no_gate`).
- [ ] Given `deploy-frontend.yml`, then it calls neither `index.yml` nor `eval-run.yml` (`tests/ci/test_workflow_rules.py::test_deploy_files_call_no_ingest_or_eval`).
- [ ] Given `frontend_sha` of a newer commit, then `_deploy` deploys that zip and writes it to `spa.git_sha`; without it, the sha of the `new` run is used (`tests/infra/test_deploy.py::test_frontend_sha`).
- [ ] Given `deploy-frontend.yml`, then its first job calls `_build.yml` for the zip only, and that run builds nothing when the zip of the sha exists (`tests/ci/test_deploy_workflows.py::test_frontend_zip_job`).
- [ ] Given a backend run that applies `api`, then the manifest has its `api.git_sha` and the contract check reads it; a `kong`-only or `worker`-only run leaves it (`tests/infra/test_deploy.py::test_api_git_sha`).
- [ ] Given no manifest, then the contract check compares the two contracts of the same run and fails when they do not fit (`tests/infra/test_contract_check.py::test_first_deploy`).
- [ ] Given `docs/runbooks/release-and-rollback.md`, then it has the SPA rollback of item 8 (older manifest version, about 5 min, open tabs cannot be undone) (`tests/ci/test_deploy_workflows.py::test_runbook_spa`).
