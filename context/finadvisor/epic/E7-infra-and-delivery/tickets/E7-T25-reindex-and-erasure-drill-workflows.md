---
key: "E7-T25"
title: "reindex-drill and erasure-drill workflows"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T13", "E1-T10", "E4-T10", "E7-T24", "E7-T16", "E7-T9", "E7-T11"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "deep-dive/04-components-and-responsibilities.md#47-ecs-run-task-jobs-api-image-d18", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order"]
issue: {"repo":"Keshav0375/FinAdvisor","number":404,"id":7043483111,"node_id":"I_kwDOSfd6OM8AAAABo9MF5w","url":"https://github.com/Keshav0375/FinAdvisor/issues/404"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
`reindex-drill.yml` runs the reindex drill, `erasure-drill.yml` runs the erasure drill and the index flip is an action of `index.yml`, all as `ecs run-task` jobs on a demo env.

## Description
Why ([14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052) row 4): "`reindex-drill`, `erasure-drill` | env_id | blue/green flip and rollback; erase + probe + proof row (phase 4)". Rollback of the index ([15.5](../../../arch/deep-dive/15-images-and-rollback.md#155-rollback-per-object)): "point the active pointer back (generation 1 is deleted only after verify)". Flow ([05-1 5.14](../../../arch/deep-dive/05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations)): build, validate (recall@10 within 2 points), flip, keep the old generation; the public tenant flips first.

Build:
1. Three `jobs` subcommands of the `fa-api` image, added to `backend/src/entrypoint.py`, with the code in `backend/src/retrieval/reindex.py`: `jobs index-flip`, `jobs reindex-drill` (both as `fa_worker`) and `jobs reindex-owner-steps` (item 2, as `fa_owner`):
   - `index-flip --gen N`: `activate` for the public tenant first, then every other tenant; `index-flip --rollback` points all tenants back. A refused step exits non-zero.
   - `reindex-drill`: build generation 2 from the embedding cache (cache misses go through `/llm/embeddings`), validate, flip, roll back, print a JSON report as the last log line. It does not retire a generation. The functions of `backend/src/retrieval/generations.py` (E1-T10) give the steps; no code builds the next generation yet, so this ticket writes it.
2. Owner steps: `owner_sql` (register the generation row, build its HNSW index) must run as `fa_owner` (login `fa_owner` with `FA_OWNER_PASSWORD`, never `DB_ADMIN_*`), each outside a transaction, and `fa_worker` may do neither. The workflow runs them first as a run-task of the `migrate` definition with the command override `["jobs","reindex-owner-steps","--gen","N"]`, because only `migrate` reads that password among the demo jobs that may serve here (ASSUMPTION). A rerun skips a valid index.
3. Task definitions: `reindex-drill` and `erasure-drill` in `terraform/app/drills.tf`; `index-flip` in `terraform/jobs/` (it is one of the `ops-prod` jobs of [14.4](../../../arch/deep-dive/14-delivery-workflows.md#144-environments-and-iac)). Families are `fa-<env_id>-reindex-drill`, `fa-<env_id>-erasure-drill` and `fa-<env_id>-index-flip`. Roles and log groups come from `core` (E7-T7). No sidecar. `erasure-drill` has `entryPoint` `["python","-m"]` and `command` `["src.erasure","run"]`; the workflow runs it with the command override `["src.erasure","run","--tenant",T,"--doc-key",K]` (E7-T24), where `T` and `K` are the repo constants `ERASURE_DRILL_TENANT_ID` and `ERASURE_DRILL_DOC_KEY` of E4-T10. They are not workflow inputs. A second drill on the same env needs a new env, because the ingest refuses an erased document. Drills have `KONG_LLM_BASE_URL=http://<internal ALB name>/llm`, the secret `KONG_LLM_API_KEY`, the Langfuse keys and the `fa_worker` password; no `OPENAI_API_KEY`. `erasure-drill` also has the secret `ERASURE_HASH_SALT` (E7-T24), and its execution role may read it. The other environment and secrets of the drills follow the `api` and `worker` row and the `worker` row of E7-T11 item 2; those of `index-flip` follow the "every api-image job" row of E7-T9 item 5 with `DB_USER=fa_worker` (ASSUMPTION; `ENV_ID` included). Secret ARNs use `secret_current`. `skip_destroy = true`. Extend `tests/infra/test_jobs_plan.py::test_job_set` (E7-T9) so its exact list of definitions includes `index-flip`. Extend `test_container_env` with the environment and secrets of `index-flip`.
4. Workflows. The two drills are separate by-hand workflows (14.5). No drill and no index flip is in a deploy or evaluation workflow ([ADR-079](../../../arch/decision-logs.md): one workflow for one job).
   - `.github/workflows/reindex-drill.yml` (dispatch, input `env_id`, role `env-admin`, refuse the prod account) runs the owner steps first, then the drill; it waits and reads the exit code. It calls no deploy and no evaluation workflow.
   - `.github/workflows/index.yml` (made by E7-T13) gets the action `index-flip` (input `action`, with `gen` and `rollback`; input names ASSUMPTION). It takes `env_id`, assumes `env-admin`, refuses the prod account (prod flips in `ops-prod`), runs the task, waits and reads the exit code.
   - `.github/workflows/erasure-drill.yml` (dispatch, input `env_id`, role `env-admin`, refuse the prod account) runs the command of E7-T24 with the erasure role.
   - Each copies the report from the logs to the job summary and a workflow artifact. Red job on a non-zero exit or a failed proof. Least-privilege permissions, a concurrency group and a time limit.

Out of scope: the generation functions (E1-T10), the erasure code and proof (E7-T24), the `index-flip` action of `ops-prod` (E8-T20), retiring a generation.

live run: E9-T5.

## Tests
- Unit: none. The drill code needs Postgres.
- Integration: `backend/tests/integration/test_reindex_drill.py`
- Plan / workflow: `tests/infra/test_workflows.py`, `tests/infra/test_drill_plan.py`

## Acceptance criteria
- [ ] Given `actionlint`, then `index.yml`, `reindex-drill.yml` and `erasure-drill.yml` pass; the action `index-flip` and the two drills take `env_id`, assume `env-admin`, refuse the prod account and call `aws ecs run-task`, `reindex-drill.yml` runs the owner steps before the drill, and `erasure-drill.yml` passes the command override `["src.erasure","run","--tenant",T,"--doc-key",K]` with the two constants of E4-T10 (`tests/infra/test_workflows.py::test_drill_workflows_shape`).
- [ ] Given the workflow files, then `reindex-drill.yml` calls no deploy and no evaluation workflow, and `index.yml` calls no deploy and no evaluation workflow (`tests/infra/test_workflows.py::test_index_does_no_deploy_or_eval`).
- [ ] Given a stub task that exits non-zero, or a report with a failed proof, then the job is red (`test_workflows.py::test_drill_failure_is_red`).
- [ ] Given the plan JSON, then the two drill definitions are in `app`, `index-flip` is in `jobs`, none has a `kong` container or `OPENAI_API_KEY`, all have `skip_destroy=true`, only the erasure one uses the erasure role, `erasure-drill` has that `entryPoint` and the secret `ERASURE_HASH_SALT`, and the families are those of item 3 (`tests/infra/test_drill_plan.py::test_drill_task_definitions`).
- [ ] Given a migrated test database with generation 2 registered and indexed, when `reindex-drill` runs, then it builds generation 2 from the cache, flips the public tenant first, rolls back, leaves every tenant on generation 1 and retires nothing (`backend/tests/integration/test_reindex_drill.py::test_reindex_drill_command`).
- [ ] Given a tenant with nothing built in generation 2, when `index-flip --gen 2` runs, then it exits non-zero and every tenant keeps its old pointer; after a full build, `index-flip --gen 2` then `--rollback` returns all pointers to 1 (`test_reindex_drill.py::test_index_flip_and_rollback`).
- [ ] Given a migrated test database and searches that run in a loop, when `reindex-drill` flips and rolls back, then no search fails or returns nothing (`backend/tests/integration/test_reindex_drill.py::test_search_during_flip`).
- [ ] Given a migrated test database, when `jobs reindex-owner-steps --gen 2` runs as `fa_owner`, then the generation row and a valid HNSW index exist, and a second run exits 0 (`backend/tests/integration/test_reindex_drill.py::test_owner_steps_as_fa_owner`).
- [ ] Given a migrated test database, after `jobs reindex-owner-steps --gen 2`, then `jobs schema-check` exits 0 (`backend/tests/integration/test_reindex_drill.py::test_schema_check_after_owner_steps`).
