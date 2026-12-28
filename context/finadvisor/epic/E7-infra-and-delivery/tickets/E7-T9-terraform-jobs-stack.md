---
key: "E7-T9"
title: "Terraform jobs: task definitions for run-task jobs"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T7", "E7-T8", "E4-T2", "E2-T10"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/04-components-and-responsibilities.md#47-ecs-run-task-jobs-api-image-d18", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals"]
issue: {"repo":"Keshav0375/FinAdvisor","number":488,"id":7315805053,"node_id":"I_kwDOSfd6OM8AAAABtA5TfQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/488"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the stack `terraform/jobs/`: the task definitions of all `run-task` jobs, built from image digests, and nothing else.

## Description
Why (14.4): "`jobs` | job task definitions only: `migrate`, `seed`, ingest, `eval-probe`, `schema-check`, ledger export and import, `smoke-ledger-check`, the `ops-prod` jobs." "Applied after the images exist and before `migrate`." Task and execution roles, security groups and log groups are in `core` (E7-T7). This stack reads them from the `core` outputs. E8-T13 adds `erase` and `erasure-replay`.

Build `terraform/jobs/` (state key `envs/<env_id>/jobs.tfstate`, default tags `project=finadvisor, env=<env_id>, stack=env`).

1. Variables: `api_image`, `kong_image`, `schema_image`, each `repo@sha256:...` (any other form fails validation), `profile` (`demo` | `prod`), `cognito_app_client_id` (output of `edge`, E7-T12; `40-migrate-seed` passes it), and from the `core` outputs `secret_current` and the ARN of `KONG_LLM_API_KEY_NEXT` (empty when there is none). `migrate` and `schema-check` use `schema_image`; all other job containers use `api_image` (16.3).
2. Every definition: Fargate, `ARM64`, 1 vCPU / 2 GB (ASSUMPTION), `skip_destroy = true`, `awslogs` to the `core` log group, family `fa-<env_id>-<name>` (ASSUMPTION; `env-down` deregisters by family name).
3. The definitions:

| Name | DB user | Profile | Note |
|---|---|---|---|
| `migrate` | `fa_owner`; `jobs migrate` uses `DB_ADMIN_USER` and `DB_ADMIN_PASSWORD` when the role `fa_owner` does not exist yet | both | `command` `["jobs","migrate"]` |
| `seed` | `fa_owner` | demo | `command` `["jobs","seed"]` (E7-T13 adds `jobs seed` with the E4-T10 seed; E7-T15 adds the Cognito users after it); Cognito grants are on its role; gets the Cognito values and `SMOKE_USER_PASSWORD` (item 5) |
| `ingest` | `fa_worker` | both | with sidecar; `entryPoint` `["python","-m","src.ingest"]` (E4-T2; the image has `WORKDIR /app` and the code in `/app/src`); E7-T13 passes `run --source <id>` as the command override |
| `eval-probe` | `fa_eval` | demo (ASSUMPTION) | with sidecar; `entryPoint` `["python","-m"]`, the caller passes the module |
| `schema-check` | `fa_app` (ASSUMPTION: it reads only the catalogs) | both | `command` `["jobs","schema-check"]` (E7-T16) |
| `ledger-import` | `fa_app` | both | export and import; `entryPoint` `["python","-m"]`, the caller passes `src.llm_gateway.ledger_export <subcommand>` |
| `smoke-ledger-check` | `fa_app` | both | reads only; `command` `["jobs","smoke-ledger-check"]` (E7-T23 adds the subcommand) |
| `tenant-create`, `user-create` | `fa_owner` | prod | commands are E8-T20 |

4. `ingest` and `eval-probe` have two containers (06 6.5): `kong` (`kong_image`, `essential=false`, health check `kong health`) and the job, named after the task (`essential=true`, `dependsOn` `kong` `HEALTHY`). No other definition has a sidecar.
5. Secrets and environment (06 6.6, parameter ARNs built from names, so the plan JSON shows them; a versioned name uses the version in `secret_current`):
   - `kong`: `OPENAI_API_KEY` (ingest project parameter in `ingest`, eval project parameter in `eval-probe`), `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `KONG_LLM_API_KEY_NEXT` when that parameter exists; `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `KONG_LLM_RATE_LIMIT_PER_MINUTE=600`.
   - `ingest` and `eval-probe` job: `KONG_LLM_BASE_URL=http://localhost:8000/llm`.
   - Every api-image container gets exactly this list, plus its additions. These are the required settings of `backend/src/config.py`. A job container never gets `OPENAI_API_KEY`.

     | Containers | Environment | Secrets (SSM) |
     |---|---|---|
     | every api-image job | `ENV_PROFILE=demo` (the value of `profile`), `ENV_ID`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` (table of item 3), `DB_POOL_SIZE=5`, `DB_STATEMENT_TIMEOUT_MS=30000` (ASSUMPTION) | `DB_PASSWORD` (of that user), `KONG_LLM_API_KEY`, `VALKEY_URL` if E2-T10 made it required (ASSUMPTION) |
     | `migrate` adds | `DB_ADMIN_USER` (the RDS master user name, `fa_admin`) | `FA_OWNER_PASSWORD`, `FA_APP_PASSWORD`, `FA_WORKER_PASSWORD`, `FA_EVAL_PASSWORD`, `DB_ADMIN_PASSWORD` (the RDS master password; both names ASSUMPTION) |
     | `seed` adds | `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `COGNITO_REGION` (all three or boot fails) | `SMOKE_USER_PASSWORD` |
     | `ingest` adds | `BRONZE_BUCKET`, `PERSIST_BUCKET`, `ATHENA_WORKGROUP`, `LANGFUSE_ENABLED=true`, `LANGFUSE_HOST` | `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` |
     | `eval-probe` adds | `PERSIST_BUCKET`, `LANGFUSE_ENABLED=true`, `LANGFUSE_HOST` | `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` |
     | `ledger-import`, `smoke-ledger-check` add | `PERSIST_BUCKET` | none |

6. Outputs: family name and ARN per definition (the workflows run them).
7. Change `jobs migrate` in `backend/src/entrypoint.py`. `Settings` (`backend/src/config.py`) gets the optional `DB_ADMIN_USER` and `DB_ADMIN_PASSWORD`, read only by `jobs migrate`. When `DB_ADMIN_USER` is set and the login as `DB_USER` fails authentication, `migrate` connects as this admin and reads `pg_roles`; it goes on only when `fa_owner` is missing. With `DB_ADMIN_USER` unset (compose, CI), `migrate` works as before. The admin has CREATEROLE and also creates the `vector` extension. Migration `0003` hands the tables to `fa_owner`; tables of later migrations must belong to `fa_owner` too (for example: the admin run stops at `0003` and `fa_owner` runs the rest, ASSUMPTION). When `fa_owner` exists, `migrate` connects as `DB_USER` and does not use the admin login. All objects belong to `fa_owner` after either run. `jobs migrate` also logs the installed pgvector version (`pgvector_version`).

Out of scope: the job commands, except the `jobs migrate` change of item 7 (the tickets named above, E1, E4, E5), the workflows that run the jobs (E7-T13), drill task definitions (in `app`, E7-T25), the `index-flip` definition (E7-T25 adds it to this stack), the daily prod schedule of `schema-check` (E8), `restore` (E8-T22). The first apply and `run-task` on AWS; live run: E9-T2.

## Tests
- Unit: none. The login fallback of `jobs migrate` depends on real PostgreSQL roles, so the integration test covers it.
- Integration: `backend/tests/integration/test_migrate_login.py` (marker `integration`).
- Plan / workflow: `tests/infra/test_jobs_plan.py`.

## Acceptance criteria
- [ ] `terraform -chdir=terraform/jobs validate`, tflint and checkov pass.
- [ ] Given the demo plan JSON, then the stack holds only `aws_ecs_task_definition` resources, exactly `migrate`, `seed`, `ingest`, `eval-probe`, `schema-check`, `ledger-import`, `smoke-ledger-check`, each `ARM64` with `skip_destroy=true`; with `profile=prod` also `tenant-create`, `user-create`, and no `seed` or `eval-probe` (`tests/infra/test_jobs_plan.py::test_job_set`).
- [ ] Given the plan JSON, then `ingest` and `eval-probe` have two containers (`kong` `essential=false` with health check `kong health`; the job `essential=true` with `dependsOn` `HEALTHY`), and the others have one (`test_jobs_plan.py::test_sidecar_shape`).
- [ ] Given the plan JSON, then `OPENAI_API_KEY` is only in `kong` containers, from the ingest parameter in `ingest` and the eval parameter in `eval-probe`; each sidecar job has `KONG_LLM_BASE_URL=http://localhost:8000/llm`; every api container has `KONG_LLM_API_KEY` (`test_jobs_plan.py::test_secret_split`).
- [ ] Given the demo plan JSON, then `seed` has the three `COGNITO_*` values and takes `SMOKE_USER_PASSWORD` from SSM (`test_jobs_plan.py::test_seed_cognito_inputs`).
- [ ] Given the plan JSON, then each definition has the DB user of the table; only `migrate` reads the admin password; only `migrate`, `seed`, `tenant-create` and `user-create` read the `fa_owner` password (`test_jobs_plan.py::test_db_users`).
- [ ] Given three different digests, then `migrate` and `schema-check` use `schema_image`, the other jobs `api_image`, the sidecars `kong_image`; a tag instead of a digest fails validation (`test_jobs_plan.py::test_images`).
- [ ] Given the demo plan JSON, then the environment and secret names and values of each container equal the list of item 5, `ENV_ID` included; with `KONG_LLM_API_KEY_NEXT` set, each `kong` container has it; `smoke-ledger-check` has `command` `["jobs","smoke-ledger-check"]`; `ingest` has `entryPoint` `["python","-m","src.ingest"]` and `seed` has `command` `["jobs","seed"]` (`tests/infra/test_jobs_plan.py::test_container_env`).
- [ ] Given the `fa-api` image, then `docker run --rm --entrypoint python <fa-api image> -m src.ingest run --help` exits 0 (output in the PR).
- [ ] Given its own empty PostgreSQL cluster (roles belong to the cluster) with a non-superuser admin that owns the database and has CREATEROLE, and the `vector` extension created by the test setup (plain PostgreSQL lets only a superuser do it; on RDS `fa_admin` can), when `jobs migrate` runs twice, then the first run connects as the admin, the second as `fa_owner`, both exit 0, `fa_owner` owns every table and the log has `pgvector_version` (`backend/tests/integration/test_migrate_login.py::test_admin_first_then_owner`).
