---
key: "E7-T14"
title: "Add env-up and the first deploy workflows"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T13", "E7-T11", "E7-T12"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#147-ttl-and-spend-guard-d24-d25", "deep-dive/14-delivery-workflows.md#149-failure-modes", "deep-dive/14-delivery-workflows.md#141-principles", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "deep-dive/17-frontend.md#1710-configjson-build-once-cache-rules", "deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone", "decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules"]
issue: {"repo":"Keshav0375/FinAdvisor","number":523,"id":7324015887,"node_id":"I_kwDOSfd6OM8AAAABtIudDw","url":"https://github.com/Keshav0375/FinAdvisor/issues/523"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add `env-up.yml`, which calls the build, migration and indexing workflows and the first `deploy-backend.yml`, `deploy-frontend.yml` and `_smoke.yml` in order, registers the environment with a TTL and sets it `up` after a green `_smoke.yml`.

## Description
Why ([14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052)): "Demo order is Keshav's: bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report". Stacks apply in the order `core`, `edge`, `jobs`, `app` (14.4).

`env-up` calls the other workflows in this order (14.5); only the small jobs `register`, `report-env` and `write-manifest` have own steps: `_preflight`; `register`; `_build` and `infra` in parallel; `_migrate-seed`; `index`; `deploy-backend`; `deploy-frontend`; `report-env`; `_smoke`; then `write-manifest`. No workflow does two of deploy, indexing and evaluation (ADR-079).

**File split.**
- E7-T13 made `_preflight.yml`, `_build.yml` (images, `images.json`, frontend zip `releases/spa/<sha>.zip`; input `zip_only`), `infra.yml`, `_migrate-seed.yml`, `index.yml` (input `corpus`), `scripts/infra/guard.py::refuse_prod` with `infra/accounts.json`, and `jobs seed`. Use them; do not rewrite them.
- This ticket makes: `env-up.yml`, the FIRST versions of `deploy-backend.yml` (applies `app`) and `deploy-frontend.yml` (uploads the zip, writes `config.json`, invalidates), and the first `_smoke.yml`.
- E7-T21 later makes `_deploy.yml` and `deploy-demo.yml` and moves `deploy-backend.yml` and `deploy-frontend.yml` onto `_deploy` (rollback).
- E7-T23 replaces the body of `_smoke.yml`. E7-T19 makes `eval-run.yml`.

Build in `.github/workflows/`. A file whose name starts with `_` has only `workflow_call`; `deploy-backend.yml` and `deploy-frontend.yml` have `workflow_call` and `workflow_dispatch`; `env-up.yml` is dispatched. All use a GitHub-hosted runner, OIDC role `env-admin`, actions pinned by SHA, read-only `permissions` by default, `timeout-minutes` on each job and a concurrency group (never cancel a running deploy, infra or indexing run):
1. `env-up.yml`, the umbrella. Inputs `env_id`, `ttl_hours` (default 10), `corpus` (`skeleton`/`full`), `eval_suite` (`none`/`smoke`; E7-T19 adds the call), `llm_mode` (`live`/`replay`), `keep_on_fail`, and `fail_at` (test only: the named job fails on purpose). It writes `registry/<env_id>.json` (`created_at`, `ttl_hours`, `status` `building`, later `up`) to the bootstrap bucket. The job `register` (own steps; it needs `_preflight`; `_build` and `infra` need it) writes the `building` entry. The jobs `register`, `report-env` and `write-manifest` declare `environment: demo`. E7-T17 adds the automatic `env-down` on failure. `_migrate-seed` sets `"migrated": true` in the same entry (E7-T13).
2. `deploy-backend.yml`, first version: apply `app`, one image variable each for `kong`, `api` and `worker`, and `cognito_app_client_id` from the `edge` output. Wait until the ECS services are stable and the `api` and `kong` target groups are healthy. In the sidecar fallback ([ADR-075](../../../arch/decision-logs.md#adr-075-demo-runs-the-real-kong-path)) there is one service and one target group. It does no indexing and no evaluation.
3. `deploy-frontend.yml`, first version: SPA only; no indexing or evaluation, and no build of its own ([17.10](../../../arch/deep-dive/17-frontend.md#1710-configjson-build-once-cache-rules), [17.11](../../../arch/deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone)). Input `frontend_sha` (default: the git sha of the run). The first job calls `_build.yml` for the zip only (inputs `zip_only` and `sha` = `frontend_sha`, ASSUMPTION; role `env-admin` of the demo account): it builds the zip if the zip of that sha does not exist, and does nothing if it exists. Then read `releases/spa/<sha>.zip` and check its SHA-256. No green gate report is needed: that rule is for prod only. Upload `/assets/*` first and keep the old files. Then write `config.json`, then `index.html` last, then invalidate these two paths. `Cache-Control`: `/assets/*` `public, max-age=31536000, immutable`; `/index.html` `no-cache`; `/config.json` `no-store`. `config.json` comes from the `edge` and `core` outputs and holds no secret: `{"environment": "demo", "apiBasePath": "/v1", "cognito": {"domain": "https://<edge output cognito_domain>", "clientId": "<app client id>"}, "release": "<git sha>"}`.
4. `_smoke.yml`, a first version: `api` target healthy and `GET <public_url>/v1/me` without a token returns 401. E7-T23 replaces its body. The last `env-up` job `write-manifest` needs `_smoke` and here only sets registry status `up` (E7-T15 adds the manifest write before that).
5. `env-report.json`: `env_id`, `public_url`, git sha, the `fa-api` and `fa-kong` digests, duration of each job, and the env outputs that `eval-run` needs ([08 8.3](../../../arch/deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)), because `eval-rw` cannot read Terraform state: the ECS cluster, the subnets, security groups and log group of the `eval-probe` run-task, the Cognito pool id and app client id, and the name of the SSM parameter that holds the demo user password. It holds names and ids only, no secret value. Upload it as an artifact and to `envs/<env_id>/env-report.json` in the bootstrap bucket. `deploy-frontend.yml` is followed by the job `report-env` (own steps) that writes the file; `_smoke` needs it. `write-manifest` reads `envs/<env_id>/env-report.json` again, adds the duration of each job, `_smoke` included, keeps every other field and uploads it.
6. Failure path: a failed job stops every later job. `fail_at=<job>` makes that job of `env-up` fail; add the input to a called workflow where the failure has to happen inside it, such as `index.yml` (ASSUMPTION). `keep_on_fail` is declared here and read by E7-T17.
7. Prod guard: `env-up.yml` and each workflow of this ticket run `refuse_prod` (E7-T13) first (`aws sts get-caller-identity`) and stop before any AWS write in the prod account.

Out of scope: demo users and the release manifest (E7-T15), destroy and auto `env-down` (E7-T17), the smoke checks (E7-T23), `eval-run.yml` (E7-T19), `_deploy`, `deploy-demo.yml`, rollback, the contract checks of a deploy, the green gate report (prod only; `env-up` and `deploy-demo` have no gate), and the schema image file (E7-T21). Live run: E9-T2; `fail_at` on AWS: E9-T5.

## Tests
- Unit: none. No new application code.
- Integration: none. The workflows touch AWS only, and `aws`, `curl` and `npm` are stubs.
- Plan / workflow: `tests/infra/test_workflows.py`; `tests/ci/test_workflow_rules.py` (present from E2-T3).
- Frontend: none. No frontend code changes; the deploy is tested as a workflow step.

## Acceptance criteria
- [ ] Given `actionlint`, then it exits 0 and every `uses:` of the new files is pinned by commit SHA (`tests/infra/test_workflows.py::test_actions_pinned`).
- [ ] Given `env-up.yml`, then every job except `register`, `report-env` and `write-manifest` only calls a workflow file (`uses:`), `_build` and `infra` do not need each other and both need `register`, which needs `_preflight`, `_migrate-seed` needs both, and `index`, `deploy-backend`, `deploy-frontend`, `report-env`, `_smoke` and `write-manifest` run after it in that order (`test_workflows.py::test_env_up_order`).
- [ ] Given `env-up.yml`, then no job other than `infra` passes a `secrets.OPENAI_API_KEY*` (`test_workflows.py::test_openai_key_only_in_infra`).
- [ ] Given `get-caller-identity` returns the id in `infra/accounts.json`, then each job exits non-zero before any other AWS call; with another id or `null` it goes on (`tests/infra/test_guard.py::test_refuses_prod`, `test_workflows.py::test_guard_first_step`).
- [ ] Given stubbed `edge` outputs, then `deploy-backend` passes the app client id as `cognito_app_client_id`, and `deploy-frontend` writes `cognito_domain` and the client id into `config.json` (`test_workflows.py::test_cognito_outputs_passed`).
- [ ] Given stubbed `core` and `edge` outputs with sentinel secret values in the environment, then `env-report.json` holds every field of item 5 and no sentinel value (`tests/infra/test_workflows.py::test_env_report_fields`).
- [ ] Given a stubbed `aws` CLI and `edge` outputs, then `deploy-frontend.yml` refuses a zip with a wrong SHA-256, uploads `/assets/*`, then `config.json`, then `index.html`, sets the three `Cache-Control` values of item 3, deletes no old object, and invalidates only `/config.json` and `/index.html`; `config.json` has exactly the fields of item 3 and no sentinel secret (`tests/infra/test_workflows.py::test_frontend_upload`).
- [ ] Given a stubbed `aws` CLI, then `deploy-backend.yml` applies `app` with the three `repo@sha256` images and fails when a service is not stable or a target group is not healthy (`tests/infra/test_workflows.py::test_backend_apply_waits_healthy`).
- [ ] Given a stubbed `aws` CLI and `curl`, then `_smoke.yml` passes only with a healthy `api` target and a 401 from `<public_url>/v1/me` without a token (`tests/infra/test_workflows.py::test_first_smoke`).
- [ ] Given `env-up.yml` with a stubbed `aws` CLI, then the registry entry is `building` with `created_at` and `ttl_hours` (default 10), and `up` only after a green `_smoke` (`tests/infra/test_workflows.py::test_registry_status_up`).
- [ ] Given `fail_at=index`, then `index.yml` exits non-zero and each later job needs it, so none runs (`tests/infra/test_workflows.py::test_fail_at_stops_later_jobs`).
- [ ] Given the workflow files, then no file named `deploy-*` calls `index.yml` or `eval-run.yml`, and `index.yml` and `eval-run.yml` (when present) call no deploy file (`tests/infra/test_workflows.py::test_deploy_index_eval_separate`; `tests/ci/test_workflow_rules.py::test_deploy_files_call_no_ingest_or_eval`).
- [ ] Given the new workflow files, then each has `permissions`, a concurrency group, a time limit per job and pinned actions (`tests/ci/test_workflow_rules.py::test_workflow_basics`).
- [ ] Given `deploy-frontend.yml` with a stubbed `aws` and `npm`: its first job calls `_build.yml` with `zip_only` for `frontend_sha`; with no zip of that sha it builds and stores one and no image; with an existing zip it builds nothing; no job needs a gate report (`tests/infra/test_workflows.py::test_frontend_zip_on_demand`).
