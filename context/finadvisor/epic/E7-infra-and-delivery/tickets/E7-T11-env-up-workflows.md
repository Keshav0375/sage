---
key: "E7-T11"
title: "env-up workflows 1a-1g: preflight to frontend and smoke hook"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T10", "E7-T8"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#149-failure-modes", "deep-dive/14-delivery-workflows.md#141-principles", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "deep-dive/09-observability.md#95-spend-control", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals"]
issue: {"repo":"Keshav0375/FinAdvisor","number":370,"id":7043449079,"node_id":"I_kwDOSfd6OM8AAAABo9KA9w","url":"https://github.com/Keshav0375/FinAdvisor/issues/370"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the `env-up` umbrella dispatch workflow and its reusable jobs 10-preflight to 70-frontend that build a full environment from nothing and register it with a TTL.

## Description
Why (14.5): "Order is Keshav's: bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report ... `env-up` (umbrella, calls 1a-1g) | inputs env_id, ttl_hours (10), corpus (`skeleton`/`full`), eval_suite (`none`/`smoke`), llm_mode (`live`/`replay`), keep_on_fail | builds and registers the env, arms the TTL; on any job failure runs `env-down` unless `keep_on_fail`."

**Prod account guard (new).** `scripts/infra/guard.py::refuse_prod(account_id, prod_account_id)` and the file `infra/accounts.json` (`{"prod_account_id": null}`; E8-T9 fills it; `null` allows, because no prod account exists yet). `env-up` and every reusable job run the guard first (account id from `aws sts get-caller-identity`) and stop with a non-zero exit before any AWS write when the id is the prod account. The demo works without a prod account.

Build in `.github/workflows/` (each file `workflow_call` and `workflow_dispatch`, GitHub-hosted runner, OIDC with the `env-admin` role, actions pinned by SHA):
1. `env-up.yml` umbrella with the inputs above; writes `registry/<env_id>.json` (`created_at`, `ttl_hours`, `status` building -> up) to the bootstrap bucket; final job `if: failure() && !inputs.keep_on_fail` calls `env-down` (E7-T13).
2. `10-preflight.yml`: fails if `registry/<env_id>.json` exists, if month-to-date AWS spend > $22 (Budgets API), if the LLM ledger read from bootstrap `ledger/` (`python -m src.llm_gateway.ledger_export mtd` from `backend/`, E2-T11) is >= $20, or if the account is within 14 days of its 6-month end (account creation date from an input variable). Creates nothing on failure.
3. `20-build-images.yml` (parallel with 30): arm64 buildx of `fa-api` and `fa-kong` (`fa-kong` from the existing `kong/`), tag = git sha, skipped if the tag exists in ECR; outputs digests.
4. `30-infra.yml`: `core` stack apply; GitHub environment secrets are written to SSM through `TF_VAR`s (D23): `OPENAI_API_KEY`, `OPENAI_API_KEY_INGEST`, `OPENAI_API_KEY_EVAL` (one per OpenAI project, E7-T6), `KONG_LLM_API_KEY`, the Langfuse keys, the DB passwords and the CloudFront secret header. `VALKEY_URL` is not a GitHub secret in the demo: Terraform writes `redis://localhost`.
5. `40-migrate-seed.yml` (step 1d) and `50-ingest-index.yml`: `aws ecs run-task` of the api image (commands owned by E1 and E4: `migrate-seed`, `ingest-index`), wait for exit code 0, upload `seed-report`, `corpus_stats`. After `40-migrate-seed` exits 0, and before the ledger import, the workflow sets `"migrated": true` in `registry/<env_id>.json`; `env-down` reads it (E7-T13). Then step 1d runs the ledger import: `aws ecs run-task` of `ledger-import` with `command` `["src.llm_gateway.ledger_export","import"]`, waits for exit code 0, and only then `50-ingest-index` starts. So after a demo rebuild the ledger and `tenant_budget.used_usd` of each tenant continue from the old total (E2-T11; fixed firm ids from E4-T10). No file for this month is not an error (ASSUMPTION); any other failure fails the job. E8-T6 later adds the runner files and the unit counter to the same command. `50-ingest-index` runs the `ingest` task definition of E7-T6, which embeds through its Kong sidecar; the workflow reads the exit code of the `ingest` container, not of `kong`.
6. `60-backend.yml` (`app` apply with the image digests) then `70-frontend.yml` (`edge` apply, SPA build upload to the SPA bucket, CloudFront invalidation, registry status `up`, TTL armed).
7. Timings of every step are written to `env-report.json`.
8. Ledger import task definition: add `ledger-import` to the `core` stack, the api image job definition (job container only, no `kong` sidecar), with the same DB settings as `migrate` (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_POOL_SIZE`, `DB_STATEMENT_TIMEOUT_MS`) but `DB_USER=fa_app` with its password as `DB_PASSWORD`, `secrets` `KONG_LLM_API_KEY` (a required `Settings` field since E2-T4), `PERSIST_BUCKET` (and `VALKEY_URL` if E7-T6 gives it to job containers). Its task role has `s3:GetObject` and `s3:PutObject` on `ledger/*` and `langfuse-units/*` of that bucket (export writes, import reads) and `s3:ListBucket` limited to those two prefixes (runner files; without it a missing object reads as 403, not 404). The image entrypoint is `src.entrypoint`, so set `entryPoint` to `["python","-m"]`; callers pass `command` `src.llm_gateway.ledger_export <subcommand and arguments>`. `eval-run` (E7-T16, `import`), the `env-up` import (E8-T6) and `env-down` step 1 (E7-T13, `export`) run it.
`80-smoke` is E7-T15; `eval-run` is E5.

The preflight stop at $20 of total ledger spend stays on purpose: do not build a new environment with less than $5 left of the $25 that the demo tenant budgets add up to.

Out of scope: destroy (E7-T13), the smoke content (E7-T15).

## Acceptance criteria
- [ ] Given `actionlint` over `.github/workflows/`, then it exits 0 and every `uses:` is pinned by commit SHA (`tests/infra/test_workflows.py::test_actions_pinned`).
- [ ] Given an existing `registry/<env_id>.json`, when `10-preflight` runs, then it fails and `aws resourcegroupstaggingapi get-resources --tag-filters Key=env,Values=<env_id>` is empty (preflight creates nothing).
- [ ] Given `mtd` exits 3 (ledger >= $20), then `10-preflight` fails with a message naming the ledger (`test_workflows.py::test_preflight_ledger_gate` with a stubbed command).
- [ ] Given a real dispatch with `corpus=skeleton`, then the run ends with registry status `up`, `env-report.json` holds a duration per job, `aws elbv2 describe-target-health` reports the target `healthy`, and `GET <public_url>/v1/me` without a token returns 401 (run link in the PR).
- [ ] Given `describe-tasks` output where `ingest` exits 1 and `kong` exits 0, then `50-ingest-index` fails; where `ingest` exits 0 and `kong` exits non-zero, then it passes (`test_workflows.py::test_ingest_waits_on_job_container`).
- [ ] Given `30-infra.yml`, then it passes the three OpenAI keys and `KONG_LLM_API_KEY` from GitHub environment secrets as `TF_VAR`s, and no other `env-up` job references a `secrets.OPENAI_API_KEY*` (`test_workflows.py::test_openai_key_only_in_infra`).
- [ ] Given a stubbed `aws` CLI, when step 1d runs, then `run-task` on `ledger-import` with `import` is called after the migrate task and before the ingest task; exit code 1 fails the job and ingest does not start (`tests/infra/test_workflows.py::test_import_after_migrate`).
- [ ] Given `get-caller-identity` returns the id in `infra/accounts.json`, then `env-up` and each reusable job exit non-zero before any other AWS call; with another id, or `null` in the file, they go on (`tests/infra/test_guard.py::test_refuses_prod`, `test_workflows.py::test_guard_first_step`).
- [ ] Given a stubbed `aws` CLI, when `40-migrate-seed` exits 0, then `registry/<env_id>.json` has `"migrated": true` and its other fields are unchanged; when it exits 1, the field is absent (`tests/infra/test_workflows.py::test_registry_migrated_flag`).
- [ ] Given `50-ingest-index` is forced to fail (input `fail_at=50`) and `keep_on_fail=false`, then `env-down` runs automatically; with `keep_on_fail=true` it does not (both run links in the PR).
- [ ] Given the `core` plan JSON, then the `ledger-import` task definition has one container (api image), `entryPoint` `["python","-m"]`, `DB_USER=fa_app`, `secrets` `DB_PASSWORD` and `KONG_LLM_API_KEY` (plus `VALKEY_URL` only under the E7-T6 rule), the five DB settings equal to those of `migrate` and no `OPENAI_API_KEY`; its task role allows exactly `s3:GetObject`/`s3:PutObject` on `ledger/*` and `langfuse-units/*` and `s3:ListBucket` for those prefixes (`tests/infra/test_core_plan.py::test_ledger_import_def`).
