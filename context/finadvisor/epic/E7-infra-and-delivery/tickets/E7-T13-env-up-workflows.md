---
key: "E7-T13"
title: "Add the build, migration and indexing workflows"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T9", "E7-T12", "E4-T10"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#149-failure-modes", "deep-dive/14-delivery-workflows.md#141-principles", "deep-dive/15-images-and-rollback.md#151-images", "deep-dive/15-images-and-rollback.md#152-build-and-checks", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/09-observability.md#95-spend-control", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals", "deep-dive/17-frontend.md#1710-configjson-build-once-cache-rules", "decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules"]
issue: {"repo":"Keshav0375/FinAdvisor","number":370,"id":7043449079,"node_id":"I_kwDOSfd6OM8AAAABo9KA9w","url":"https://github.com/Keshav0375/FinAdvisor/issues/370"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add `_preflight.yml`, `_build.yml`, `infra.yml`, `_migrate-seed.yml` and `index.yml`: they check, build the images and the frontend zip, apply `core` and `edge`, migrate, seed and index a demo environment.

## Description
Why ([14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052)): "Demo order is Keshav's: bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report". Stacks apply in the order `core`, `edge`, `jobs`, `app` (14.4).

No workflow does two of deploy, indexing and evaluation (ADR-079).

**File split.**
- This ticket makes: `_preflight.yml`, `_build.yml` (images and frontend zip, once per git sha), `infra.yml`, `_migrate-seed.yml`, `index.yml`, the prod guard and `jobs seed`.
- E7-T14 makes `env-up.yml`, which calls them in order, the first `deploy-backend.yml`, `deploy-frontend.yml` and `_smoke.yml`, the environment registry and `env-report.json`.
- E7-T19 makes `eval-run.yml`.

Build in `.github/workflows/`. A file whose name starts with `_` has only `workflow_call`; `infra.yml` and `index.yml` have `workflow_call` and `workflow_dispatch`. All use a GitHub-hosted runner, OIDC role `env-admin`, actions pinned by SHA, read-only `permissions` by default, `timeout-minutes` on each job and a concurrency group (never cancel a running deploy, infra or indexing run):
1. `_preflight.yml`. Fails, and creates nothing, if `registry/<env_id>.json` exists, if month-to-date AWS spend is > $28 (Budgets API), if the LLM ledger in the bootstrap bucket is >= $20 (`python -m src.llm_gateway.ledger_export mtd` from `backend/`, E2-T13), or if the account is within 14 days of its 6-month end (account creation date from an input variable). The registry entry is written by `env-up` (E7-T14).
2. `_build.yml`, beside `infra.yml`. arm64 buildx of `fa-api` (from the repository root with `-f backend/Dockerfile`) and `fa-kong` (`kong/Dockerfile`). Immutable tag `sha-<git>`, `sbom: true` and provenance. It skips a tag that ECR holds. It uploads the artifact `images.json` (git sha and both digests). Every later step deploys `repo@sha256`. The same workflow builds the frontend zip once for all environments ([17.10](../../../arch/deep-dive/17-frontend.md#1710-configjson-build-once-cache-rules)): `npm ci` and `npm run build` in `frontend/` with no `VITE_*` value, stored as `releases/spa/<git sha>.zip` in the bootstrap bucket without any `*.map` file; the maps go to `releases/spa/<git sha>-maps.zip` in the same bucket (it is `PERSIST_BUCKET`, E7-T3; 17.12). If the zip of a sha exists, it is not built again. `images.json` also holds the SHA-256 of the zip. The workflow has the inputs `sha` (default: the git sha of the run; it checks out and builds that commit) and `zip_only` (ASSUMPTION): with `zip_only` it builds only the frontend zip, no image (E7-T14 calls it so).
3. `infra.yml`: apply `core`, then `edge`. GitHub environment secrets go to the stacks as `TF_VAR`s and from there to SSM: `OPENAI_API_KEY`, `OPENAI_API_KEY_INGEST`, `OPENAI_API_KEY_EVAL`, `KONG_LLM_API_KEY`, `KONG_LLM_API_KEY_NEXT` (only when it is set), and the Langfuse keys. Each live version of `secret_versions` has its own `TF_VAR` value (E7-T6). The DB passwords and `SMOKE_USER_PASSWORD` are not GitHub secrets: `core` makes them random in Terraform and writes them to SSM (E7-T6). The CloudFront secret header is made by `core`, not by GitHub. `VALKEY_URL` is not a GitHub secret in the demo.
4. `_migrate-seed.yml`: apply `jobs` with `cognito_app_client_id` from the `edge` output and the `fa-api` and `fa-kong` digests (schema image = the new `fa-api` digest, 16.3; ASSUMPTION: `jobs` is applied in this workflow), then `aws ecs run-task` of `migrate`, then `seed`, then ledger import (task definitions and commands from E7-T9; import command `src.llm_gateway.ledger_export import`). Each must exit 0 before the next starts. A missing ledger file for this month is not an error (ASSUMPTION). After `migrate` exits 0, set `"migrated": true` in the registry entry (E7-T17 reads it). Upload `seed-report`. Add `jobs seed` to `backend/src/entrypoint.py`: it runs the E4-T10 seed command and passes on its exit code (E7-T15 adds the Cognito script after it). The key is `registry/<env_id>.json` in the bootstrap bucket; a stub supplies it in tests.
5. `index.yml`, after `seed` (by hand or called; `env-up` of E7-T14 keeps that order): one `run-task` of the ingest definition per source, with the command override `run --source <id>` (it embeds through its Kong sidecar, builds HNSW and runs dbt). Inputs `env_id` and `corpus` (values: ASSUMPTION): `skeleton` = `s2` and `firms`; `full` = every source of E4 and `firms`. Read the exit code of the job container, not of `kong`. Upload `corpus_stats` and the quarantine count. A run publishes a new index generation (14.5) through the ingest command (ASSUMPTION); `index-flip` is a separate action (E7-T25). `index.yml` does no deploy and no evaluation, and calls no such workflow.
6. Prod guard: `scripts/infra/guard.py::refuse_prod(account_id, prod_account_id)` and `infra/accounts.json` (`{"prod_account_id": null}`; E9-T7 fills it; `null` allows). `env-up` and each called workflow run it first (`aws sts get-caller-identity`) and stop before any AWS write in the prod account. This ticket writes the guard and adds it as the first step of its five workflows.

Out of scope: `env-up.yml`, the deploy and smoke workflows, the registry entry and `env-report.json` (E7-T14), demo users and the release manifest (E7-T15), destroy and auto `env-down` (E7-T17), `eval-run.yml` (E7-T19), the schema image file (E7-T21). Live run: E9-T2.

## Tests
- Unit: `tests/infra/test_guard.py`; `backend/tests/test_entrypoint.py`.
- Integration: none. `jobs seed` only calls the E4-T10 seed, which has its own Postgres tests; the workflows touch AWS only, and `aws` is a stub.
- Plan / workflow: `tests/infra/test_workflows.py` (includes `::test_build_zip_only`); `tests/ci/test_workflow_rules.py` (present from E2-T3).
- Frontend: none. No frontend code changes; the build is tested as a workflow step.

## Acceptance criteria
- [ ] Given `actionlint`, then it exits 0 and every `uses:` is pinned by commit SHA (`tests/infra/test_workflows.py::test_actions_pinned`).
- [ ] Given a stubbed `aws` CLI with an existing registry entry, AWS spend $28.01, ledger exit code 3, or an account 13 days from its end, then preflight fails and names the reason, and makes no write call; with $27.99 it passes (`tests/infra/test_workflows.py::test_preflight_gates`).
- [ ] Given `infra.yml`, then it applies `core` before `edge` (`tests/infra/test_workflows.py::test_infra_order`).
- [ ] Given a stubbed `aws` CLI, then `_migrate-seed` applies `jobs` and runs `migrate`, `seed`, ledger import in that order; a failed task stops the rest; `"migrated": true` is set only when `migrate` exits 0 (`test_workflows.py::test_migrate_seed_import`).
- [ ] Given `describe-tasks` output where the job container exits 1 and `kong` exits 0, then `index.yml` fails; the reverse passes (`test_workflows.py::test_ingest_waits_on_job_container`).
- [ ] Given `infra.yml`, then it passes the secrets of item 3 as `TF_VAR`s and no DB password or `SMOKE_USER_PASSWORD` (`test_workflows.py::test_openai_key_only_in_infra`).
- [ ] Given `get-caller-identity` returns the id in `infra/accounts.json`, then each job exits non-zero before any other AWS call; with another id or `null` it goes on (`tests/infra/test_guard.py::test_refuses_prod`, `test_workflows.py::test_guard_first_step`).
- [ ] Given a stubbed `aws` CLI, then `corpus=skeleton` runs the ingest definition with `run --source s2` and `run --source firms`, `full` runs every E4 source and `firms` (`tests/infra/test_workflows.py::test_corpus_sources`).
- [ ] Given `_build.yml`, then `fa-api` is built with the repository root as context and `-f backend/Dockerfile` (`test_workflows.py::test_api_build_context`).
- [ ] Given stubbed `edge` outputs, then `_migrate-seed` passes the app client id as `cognito_app_client_id` (`test_workflows.py::test_cognito_outputs_passed`).
- [ ] Given `jobs seed`, then it runs the E4-T10 seed and a failed seed exits non-zero (`backend/tests/test_entrypoint.py::test_jobs_seed`).
- [ ] Given `_build.yml` with a stubbed `aws` and `npm`: the build gets no `VITE_*` value and stores `releases/spa/<sha>.zip` with its SHA-256 in `images.json`; if the zip or an image tag of the sha exists, it is not built again; the zip holds no `*.map` and the maps zip is stored in the same bucket (`tests/infra/test_workflows.py::test_build_once`).
- [ ] Given `_build.yml` with `zip_only`, a `sha` other than the run's, and a stubbed `aws` and `npm`, then it builds and stores only the frontend zip of that `sha` and no image (`tests/infra/test_workflows.py::test_build_zip_only`).
- [ ] Given the new workflow files, then each has `permissions`, a concurrency group, a time limit per job and pinned actions (`tests/ci/test_workflow_rules.py::test_workflow_basics`).
