---
key: "E7-T13"
title: "env-up workflows: preflight to frontend and smoke hook"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T9", "E7-T11", "E7-T12", "E4-T10"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#147-ttl-and-spend-guard-d24-d25", "deep-dive/14-delivery-workflows.md#149-failure-modes", "deep-dive/14-delivery-workflows.md#141-principles", "deep-dive/15-images-and-rollback.md#151-images", "deep-dive/15-images-and-rollback.md#152-build-and-checks", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/09-observability.md#95-spend-control", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals"]
issue: {"repo":"Keshav0375/FinAdvisor","number":370,"id":7043449079,"node_id":"I_kwDOSfd6OM8AAAABo9KA9w","url":"https://github.com/Keshav0375/FinAdvisor/issues/370"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the `env-up` umbrella workflow and its jobs 10-preflight to 70-frontend. They build a demo environment from nothing, register it with a TTL, and set it `up` after a green `80-smoke`.

## Description
Why ([14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052)): "Demo order is Keshav's: bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report". Stacks apply in the order `core`, `edge`, `jobs`, `app` (14.4).

Build in `.github/workflows/` (each file `workflow_call` and `workflow_dispatch`, GitHub-hosted runner, OIDC role `env-admin`, actions pinned by SHA):
1. `env-up.yml`, the umbrella. Inputs `env_id`, `ttl_hours` (default 10), `corpus` (`skeleton`/`full`), `eval_suite` (`none`/`smoke`; E7-T19 adds the call), `llm_mode` (`live`/`replay`), `keep_on_fail`, and `fail_at` (test only: the named job fails on purpose). It writes `registry/<env_id>.json` (`created_at`, `ttl_hours`, `status` `building`, later `up`) to the bootstrap bucket. E7-T16 adds the automatic `env-down` on failure.
2. `10-preflight.yml`. Fails, and creates nothing, if `registry/<env_id>.json` exists, if month-to-date AWS spend is > $28 (Budgets API), if the LLM ledger in the bootstrap bucket is >= $20 (`python -m src.llm_gateway.ledger_export mtd` from `backend/`, E2-T11), or if the account is within 14 days of its 6-month end (account creation date from an input variable).
3. `20-build-images.yml`, beside `30-infra`. arm64 buildx of `fa-api` (from the repository root with `-f backend/Dockerfile`) and `fa-kong` (`kong/Dockerfile`). Immutable tag `sha-<git>`, `sbom: true` and provenance. It skips a tag that ECR holds. It uploads the artifact `images.json` (git sha and both digests). Every later step deploys `repo@sha256`.
4. `30-infra.yml`: apply `core`, then `edge`. GitHub environment secrets go to the stacks as `TF_VAR`s and from there to SSM: `OPENAI_API_KEY`, `OPENAI_API_KEY_INGEST`, `OPENAI_API_KEY_EVAL`, `KONG_LLM_API_KEY`, `KONG_LLM_API_KEY_NEXT` (only when it is set), and the Langfuse keys. Each live version of `secret_versions` has its own `TF_VAR` value (E7-T6). The DB passwords and `SMOKE_USER_PASSWORD` are not GitHub secrets: `core` makes them random in Terraform and writes them to SSM (E7-T6). The CloudFront secret header is made by `core`, not by GitHub. `VALKEY_URL` is not a GitHub secret in the demo.
5. `40-migrate-seed.yml`: apply `jobs` with `cognito_app_client_id` from the `edge` output and the `fa-api` and `fa-kong` digests (schema image = the new `fa-api` digest, 16.3; ASSUMPTION: `jobs` is applied in this workflow), then `aws ecs run-task` of `migrate`, then `seed`, then ledger import (task definitions and commands from E7-T9; import command `src.llm_gateway.ledger_export import`). Each must exit 0 before the next starts. A missing ledger file for this month is not an error (ASSUMPTION). After `migrate` exits 0, set `"migrated": true` in the registry entry (E7-T16 reads it). Upload `seed-report`. Add `jobs seed` to `backend/src/entrypoint.py`: it runs the E4-T10 seed command and passes on its exit code (E7-T14 adds the Cognito script after it).
6. `50-ingest-index.yml`, after `seed`: one `run-task` of the ingest definition per source, with the command override `run --source <id>` (it embeds through its Kong sidecar, builds HNSW and runs dbt). Input `corpus` (ASSUMPTION): `skeleton` = `s2` and `firms`; `full` = every source of E4 and `firms`. Read the exit code of the job container, not of `kong`. Upload `corpus_stats` and the quarantine count.
7. `60-backend.yml`: apply `app`, one image variable each for `kong`, `api` and `worker`, and `cognito_app_client_id` from the `edge` output. Wait until the ECS services are stable and the `api` and `kong` target groups are healthy. In the sidecar fallback ([ADR-075](../../../arch/decision-logs.md#adr-075-demo-runs-the-real-kong-path)) there is one service and one target group.
8. `70-frontend.yml`: SPA upload only. Build with the `VITE_*` Cognito values of this env (`VITE_COGNITO_DOMAIN` from the `edge` output `cognito_domain`, E7-T12), store the zip as `releases/spa/<sha>.zip` under the env id in the bootstrap bucket (ASSUMPTION), sync to the SPA bucket, invalidate CloudFront.
9. `80-smoke.yml`, a first version: `api` target healthy and `GET <public_url>/v1/me` without a token returns 401. E7-T18 replaces its body. The last `env-up` job `write-manifest` needs `80-smoke` and here only sets registry status `up` (E7-T14 adds the manifest write before that).
10. Prod guard: `scripts/infra/guard.py::refuse_prod(account_id, prod_account_id)` and `infra/accounts.json` (`{"prod_account_id": null}`; E8-T10 fills it; `null` allows). `env-up` and each reusable job run it first (`aws sts get-caller-identity`) and stop before any AWS write in the prod account.
11. `env-report.json`: `env_id`, `public_url`, git sha, the `fa-api` and `fa-kong` digests, duration of each job, and the env outputs that `eval-run` needs ([08 8.3](../../../arch/deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)), because `eval-rw` cannot read Terraform state: the ECS cluster, the subnets, security groups and log group of the `eval-probe` run-task, the Cognito pool id and app client id, and the name of the SSM parameter that holds the demo user password. It holds names and ids only, no secret value. Upload it as an artifact and to `envs/<env_id>/env-report.json` in the bootstrap bucket.

Out of scope: demo users and the release manifest (E7-T14), destroy and auto `env-down` (E7-T16), the smoke checks (E7-T18), `eval-run` (E7-T19), `_deploy`, rollback and the schema image file (E7-T21).

Until `env-down` exists (E7-T16), destroy each real env by hand, in the order `app`, `jobs`, `edge`, `core`; then deregister its task definition revisions.

## Acceptance criteria
- [ ] Given `actionlint`, then it exits 0 and every `uses:` is pinned by commit SHA (`tests/infra/test_workflows.py::test_actions_pinned`).
- [ ] Given a stubbed `aws` CLI with an existing registry entry, AWS spend $28.01, ledger exit code 3, or an account 13 days from its end, then preflight fails and names the reason, and makes no write call; with $27.99 it passes (`tests/infra/test_workflows.py::test_preflight_gates`).
- [ ] Given `env-up.yml`, then `20-build-images` and `30-infra` do not need each other, `30-infra` applies `core` before `edge`, `40-migrate-seed` needs both, and `60-backend`, `70-frontend`, `80-smoke` and `write-manifest` run in that order (`test_workflows.py::test_env_up_order`).
- [ ] Given a stubbed `aws` CLI, then `40-migrate-seed` applies `jobs` and runs `migrate`, `seed`, ledger import in that order; a failed task stops the rest; `"migrated": true` is set only when `migrate` exits 0 (`test_workflows.py::test_migrate_seed_import`).
- [ ] Given `describe-tasks` output where the job container exits 1 and `kong` exits 0, then `50-ingest-index` fails; the reverse passes (`test_workflows.py::test_ingest_waits_on_job_container`).
- [ ] Given `30-infra.yml`, then it passes the secrets of item 4 as `TF_VAR`s and no DB password or `SMOKE_USER_PASSWORD`, and no other `env-up` job references `secrets.OPENAI_API_KEY*` (`test_workflows.py::test_openai_key_only_in_infra`).
- [ ] Given `get-caller-identity` returns the id in `infra/accounts.json`, then each job exits non-zero before any other AWS call; with another id or `null` it goes on (`tests/infra/test_guard.py::test_refuses_prod`, `test_workflows.py::test_guard_first_step`).
- [ ] Given `gh workflow run env-up.yml -f corpus=skeleton`, then the run is green, the registry status is `up`, `env-report.json` has a duration per job, and `curl -s -o /dev/null -w '%{http_code}' <public_url>/v1/me` prints `401` (run link in the PR).
- [ ] Given the same dispatch with `fail_at=50-ingest-index`, then `50-ingest-index` is red and no later job runs.
- [ ] Given a stubbed `aws` CLI, then `corpus=skeleton` runs the ingest definition with `run --source s2` and `run --source firms`, `full` runs every E4 source and `firms`, all after `seed` (`tests/infra/test_workflows.py::test_corpus_sources`).
- [ ] Given `20-build-images.yml`, then `fa-api` is built with the repository root as context and `-f backend/Dockerfile` (`test_workflows.py::test_api_build_context`).
- [ ] Given stubbed `edge` outputs, then `40-migrate-seed` and `60-backend` pass the app client id as `cognito_app_client_id`, and `70-frontend` sets `VITE_COGNITO_DOMAIN` to `cognito_domain` (`test_workflows.py::test_cognito_outputs_passed`).
- [ ] Given `jobs seed`, then it runs the E4-T10 seed and a failed seed exits non-zero (`backend/tests/test_entrypoint.py::test_jobs_seed`).
- [ ] Given stubbed `core` and `edge` outputs with sentinel secret values in the environment, then `env-report.json` holds every field of item 11 and no sentinel value (`tests/infra/test_workflows.py::test_env_report_fields`).
