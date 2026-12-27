# Tickets check: verdict (boss:reviewer, 2026-12-27)

**Verdict: FAIL.** 3 BLOCKER, 15 MAJOR, 27 MINOR (duplicates merged). The numbering is sound; the content of some E7 and E8 tickets is not.

| Part | Checker (researcher:skeptic) | Result | Full report |
|---|---|---|---|
| 1 Split pairs, scripts | a9ffde7abd3b67a52 | No criterion lost or doubled. Mentions and `depends_on`: MINOR defects | tickets-check-1.md |
| 2 E7 walk | aa0018a7ebaba4c58 | Fails: I1 BLOCKER, 9 MAJOR | tickets-check-2.md |
| 3 E8 walk | ac2a1aea41e66756e | Fails: O1, O2 BLOCKER, 3 MAJOR. E8-T27 blocks nothing | tickets-check-3.md |
| 4 Coverage | af55c4c330a9a9f84 | 3 MAJOR. No path lets users or CloudFront reach Kong. Fourth set agrees in the tickets | tickets-check-4.md |

Scripts (run by checker 1): `check_plan.py` without `--write` exit 0 (130 tickets, 800 anchors, no later dependency, no cycle); `links.py` exit 0, 0 broken in 170 files.

Paths: `P` = /Users/keshav/Projects/sage/context/finadvisor; `T7/` = P/epic/E7-infra-and-delivery/tickets/; `T8/` = P/epic/E8-observability/tickets/; `A/` = P/arch/deep-dive/. A file name is shortened to its key.
"Reviewer" marks what I read again myself, or where I changed a checker's fix or grade.

## BLOCKER

### I1. The first `migrate` has no database login (E7-T9, E7-T6)
- Ticket `T7/E7-T9:29`: "`fa_owner`; the first run needs the RDS admin, the login that E7-T7 chose". `:46-47` give only "`DB_PASSWORD` (of that user)" and the four `FA_*_PASSWORD` values; `:66` requires exactly this list. E7-T7 names no login; E7-T6 outputs no admin user.
- Arch `A/05-data-model-and-storage.md:65`: "NOCREATEROLE, so the first migrate runs as the RDS admin (0003 docstring)".
- Effect: every new demo env is empty, so `fa_owner` does not exist and `40-migrate-seed` fails. Reviewer: confirmed in the text.
- Fix (Reviewer: changed. The checker's fix runs every migrate as the admin; `A/05:65` says only the first run does, and `fa_owner` owns all objects):
  - E7-T6 item 2, add: "The master user name is `fa_admin` (ASSUMPTION), a `core` output."
  - E7-T9 `:29`, replace the cell: "`fa_owner`; `jobs migrate` uses `DB_ADMIN_USER` and `DB_ADMIN_PASSWORD` when the role `fa_owner` does not exist yet".
  - E7-T9 `:47`, `migrate` adds: environment `DB_ADMIN_USER`, secret `DB_ADMIN_PASSWORD` (the RDS master password; names ASSUMPTION).
  - E7-T9 Build, add: "Change `jobs migrate` in `backend/src/entrypoint.py` for this choice. All objects belong to `fa_owner` after either run." In Out of scope, except this change from "the job commands".
  - E7-T9 criterion, add: "Given an empty PostgreSQL with a non-superuser admin that has CREATEROLE, when `jobs migrate` runs twice, then the first run connects as the admin, the second as `fa_owner`, both exit 0 and `fa_owner` owns every table (`backend/tests/integration/test_migrate_login.py`)."
  - E7-T9 `:63`, end: "only `migrate` reads the admin password; only `migrate`, `seed`, `tenant-create` and `user-create` read the `fa_owner` password".
  - To verify first: what migration 0003 does about ownership (the FinAdvisor repo was out of scope).

### O1. The launch restore drill with the switch cannot run (E8-T23)
- Ticket `T8/E8-T23:27`: "In `drill` mode delete the instance (no final snapshot) ... In `real` mode keep it." `:32`: "In `drill` mode `restore_drill.py` first runs the `erase` job ... Do the switch for real in the drill before launch." `:46` needs the real drill "with the switch".
- Arch `A/14-delivery-workflows.md` 14.8.2: "point-in-time restore to a new instance, erasure replay, switch"; "Restore drill (PITR, erasure replay, measured RTO) before launch".
- Effect: `drill` deletes the instance that the switch must import; `real` never runs `erase`. The criterion cannot be met. Reviewer: confirmed.
- Fix:
  - Item 1, add: "Input `switch` (boolean, default false, `drill` mode only). With `switch=true` the script runs `erase` and all steps, names the instance `fa-restore-<date>` and keeps it."
  - Item 1e: "In `drill` mode with `switch=false` delete the instance (...)."
  - `:32`, replace the last two sentences: "The launch drill runs with `switch=true`, then does the switch PR. Later drills run with `switch=false` (ASSUMPTION)."
  - `:39`, start: "Given a stubbed `aws` CLI, then in `drill` mode with `switch=false` ...". `:40`, add: "given `drill` with `switch=true`, `erase` runs, the name starts with `fa-restore-` and nothing is deleted".

### O2. An E8-T19 criterion needs E8-T21
- Ticket `T8/E8-T19:40`: "Given a real dispatch after the first prod deploy, then the job reads the findings of both images".
- Arch `A/14-delivery-workflows.md` 14.4.1: the first prod deploy is steps 1 to 5, "Tickets E8-T20 (workflow) and E8-T21 (first run)".
- Effect: E8-T19 cannot close in number order. Reviewer: `T8/E8-T18:40` already puts both digests in prod, so a change of words is enough.
- Fix: replace "after the first prod deploy" with "after the `scope=data` run of E8-T18 (both images are in the prod ECR then)". Check that the job finds images through the `jobs` definitions, not only through services.

## MAJOR: E7

### I2. S3 grants are missing (E7-T7, E7-T3)
- Ticket `T7/E7-T7:37` makes roles for "ledger export, ledger import ... reindex drill"; items `:38-44` give them no S3 grant. `:42` gives the erasure drill only "`s3:DeleteObjectVersion` on the env buckets".
- Users: `T7/E7-T16:31` exports with the `ledger-import` definition; `T7/E7-T23:24` "delete the bronze-cache and embedding-cache entries in the persist bucket".
- Arch `A/05-1-rls-indexes-versioning-and-deletion.md` 5.15 step 5: "the bronze cache and embedding cache entries for the subject are deleted too". `A/08-security-and-privacy.md:91`: "each job family has its own task role and execution role" (it lists no S3 grant: arch gap).
- Fix, E7-T7 item 2, add: "ledger import (one definition does export and import; drop the separate ledger export role): get and put on `ledger/*` of the persist bucket; reindex drill: get and put on `embeddings/*`; erasure drill: also `DeleteObject`, `DeleteObjectVersion`, `ListBucketVersions` on the cache prefixes of the persist bucket; `s3:ListBucket` for every role that reads an object that may not exist. The cache prefixes are `embeddings/` and the bronze-cache prefix of E4-T3." Add to `:52`: "the ledger import role can get and put `ledger/*`". E7-T3 item 3: "`env-admin` also lists the bootstrap bucket".

### I3. Four env buckets, but the code knows one (E7-T6, E7-T7, E4-T9)
- Ticket `T7/E7-T6:27`: "Env S3 buckets for bronze, silver, quarantine and events ... All: Block Public Access, TLS-deny."
- Arch `A/05-data-model-and-storage.md:104` has only "`BRONZE_BUCKET`, `PERSIST_BUCKET`"; `:11`: "S3, versioned, encrypted (D11) | `bronze/{sha256}` ... `silver/` ... `quarantine/`; `events/` ...; `gold/` Parquet". No ticket builds versioning, `gold/` or an Athena result location. Reviewer: the only variable names in E4 and E7 are the same two.
- Fix, E7-T6 item 3: "One env data bucket with the prefixes `bronze/`, `silver/`, `quarantine/`, `events/`, `gold/`, `athena-results/`: versioned, encrypted, Block Public Access, TLS-deny. Its name is `BRONZE_BUCKET`. A separate CloudFront log bucket (objects expire after 30 days, ASSUMPTION)." E7-T7 `:41`: add `gold/` and `athena-results/`. E4-T9 item 4: "the workgroup result location is `athena-results/` of that bucket (variable)".

### I4. A key rotation cannot work (E7-T6, T9, T11, T13)
- Ticket `T7/E7-T11:37`: "Secrets: `OPENAI_API_KEY` (chat project), `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`." `T7/E7-T9:40` the same. `T7/E7-T21:32`: "Kong accepts both keys first". No variable selects `v1` or `v2` in a task definition.
- Arch `A/06-interfaces-and-contracts.md` 6.6: "`KONG_LLM_API_KEY_NEXT` (kong containers, optional: the second consumer credential during a rotation)"; "A rotated secret gets a **new** SSM parameter name ..., then a new task definition".
- Fix: E7-T6 item 5: "`secret_versions` (name to live versions) and `secret_current` (name to version) are variables and `core` outputs; each version has its own `TF_VAR` value." E7-T9 item 5 and E7-T11 item 2: "Secret ARNs use `secret_current`. A `kong` container also gets `KONG_LLM_API_KEY_NEXT` when that parameter exists." E7-T13 item 4: pass `KONG_LLM_API_KEY_NEXT`. Add to both list criteria: "with `KONG_LLM_API_KEY_NEXT` set, each `kong` container has it".

### I5. The erasure hash salt is never created (E7-T23, T24, E8-T13)
- Ticket `T7/E7-T23:21`: "ASSUMPTION: the hash salt is a secret that survives a database restore." No SSM list, env list or grant has it.
- Arch `A/05-1` 5.15 step 1: "salted hash of `doc_key` and `sha256` ...; a write guard in the ingest path reads it".
- Fix, E7-T23: "`ERASURE_HASH_SALT` (name ASSUMPTION): this ticket adds the SSM SecureString to `terraform/core/` (random in the demo; E8-T13 takes it from a GitHub `prod` secret), the secret to the `ingest` definition in `terraform/jobs/` and the execution-role grant, and updates `test_container_env`." E7-T24 item 3: the erasure drill gets it. E8-T13: `ingest`, `erase` and `erasure-replay` get it.

### I6. `eval-rw` cannot log in (E7-T3)
- Ticket `T7/E7-T19:21`: "The run logs in as a user of the `eval` tenant". `T7/E7-T12:30`: the only password flow is "`ALLOW_ADMIN_USER_PASSWORD_AUTH`". The `eval-rw` list in `T7/E7-T3:29` has no Cognito call.
- Arch `A/14-delivery-workflows.md` 14.5 row 2: "target `env` against the live URL". `A/08` 8.3 `eval-rw` row has the same gap.
- Fix, E7-T3 item 3, `eval-rw`: "`cognito-idp:AdminInitiateAuth` on user pools tagged with an env, and `ssm:GetParameter` on the smoke user password parameter of an env"; test both in `test_oidc_roles`. Same line in arch 08 8.3.

### I7. `schema-check` fails after a reindex (E7-T15)
- Ticket `T7/E7-T15:22` compares "indexes (`pg_get_indexdef`)"; `T7/E7-T24:25`: "`owner_sql` (register the generation row, build its HNSW index)".
- Arch `A/05-1` 5.14: "its own partial HNSW index ... written by migrations or by `owner_sql`"; "keep the old generation for rollback".
- Effect: every deploy after a drill or a real flip is red, also the daily prod check.
- Fix, E7-T15 item 1: "indexes, without the per-generation HNSW indexes of `chunks` (`owner_sql` makes them)". E7-T24 criterion, add: "after `reindex-owner-steps --gen 2`, `jobs schema-check` exits 0". (Reviewer: put this test in E7-T24, because E7-T15 comes before the command exists.)

### I8. `env-down` fails on the SPA bucket and the Athena workgroup (E7-T12, E4-T9)
- Ticket `T7/E7-T16:22-23`: "3. Destroy `app` and `jobs`; destroy `edge` in parallel ... 4. Delete S3 object versions". The filled SPA bucket is in `edge`. Neither ticket sets `force_destroy`.
- Arch `A/14` 14.6 step 4: "do not rely on `force_destroy` alone".
- Fix: E7-T12 item 1: "The SPA bucket has `force_destroy = true`." E4-T9 item 4: "`force_destroy = true` on the workgroup" (Athena needs a recursive delete once queries ran).

### I9 (= S1). The `psql` criterion of E7-T7 has no path to the database
- Ticket `T7/E7-T7:54`: "Given a real apply in a scratch env, then `psql -c "CREATE EXTENSION vector; ...`". `:34`: `rds` inbound "5432 from `api`, `worker`, `jobs`"; no task definition exists before E7-T9.
- Arch `A/08-security-and-privacy.md:44`: "SG ingress from the api, worker and job SGs only, no public access".
- Reviewer: checker 1 said MINOR, checker 2 MAJOR. MAJOR: the text gives no way to do it. The facts do not conflict.
- Fix: replace E7-T7 `:54` with "Given `terraform destroy` of a scratch env, then the tagging API returns no resource with that `env` (output pasted)." Add to E7-T11: "Given the built env after `migrate`, then the `migrate` task log shows pgvector 0.8.1 or higher (value in the PR)."

### I10. An IAM criterion contradicts the shared demo role (E7-T7)
- Ticket `T7/E7-T7:52`: "no role of `api` can write S3"; `:37`: "The demo `api` and `worker` share one task role (the union)".
- Arch `A/08` 8.3: "demo shared task role | the union of `api` and `worker`".
- Fix `:52`: replace the last clause with "the shared role `fa-<env_id>-app-task` (ASSUMPTION) writes S3 only under the worker prefixes of item 2". E8-T13 keeps "api cannot write" for prod.

### C2 (= I13). E7-T14 copies the wrong `scripts` folder
- Ticket `T7/E7-T14:23`: "Also add `COPY scripts` in the runtime stage of `backend/Dockerfile`." E4-T9 `:28`: "Prefix every `COPY` source in `backend/Dockerfile` with `backend/`."
- Arch `A/15-images-and-rollback.md:12`: "the build context is the repository root".
- Fix: "Also add `COPY backend/scripts/ ./scripts/` in the runtime stage." Criterion: "Given the built `fa-api` image, then `scripts/demo_cognito_users.py` is in its work directory (`tests/compose/check_compose.sh`)."

### C3 (= I15). `_deploy` does not say what `worker` means in the demo (E7-T21)
- Ticket `T7/E7-T21:26`: "`kong` + smoke check, `api` + smoke check, `worker`, SPA"; `:41`: "the first `app` apply makes all three services". `T7/E7-T11:47`: "there are exactly two services `api` and `kong`".
- Arch `A/14-delivery-workflows.md:59`: "Demo: two services, one task [`api`, `worker`, `valkey`] ... and `kong`".
- Fix, item 2, add: "Demo: there is no `worker` service. The `worker` step (and scope `worker`) applies `app` with `worker_image` and checks the PRIMARY deployment of the `api` service; the first demo apply makes two services (ASSUMPTION)." `:41`: "makes all services of the profile". Criterion: "Given `env=demo` and `scope=all`, then no ECS call names a `worker` service (`tests/infra/test_deploy.py::test_demo_worker_in_api_task`)."

### C1. No ticket runs the infrastructure tests in CI (E7-T3, E4-T9, E8-T25)
- Ticket `T7/E7-T3:34`: the `iac` job runs "`terraform fmt -check -recursive`, `terraform init -backend=false && terraform validate`, `tflint`". No ticket adds a step for `tests/infra/`, `terraform test`, `warehouse/dbt/tests` or `tests/load`. `T8/E8-T4:39` expects "`terraform test` on the `app` stack in CI".
- Arch `A/16-everything-as-code.md:25`, CI check: "plan JSON tests in `tests/infra/`".
- ASSUMPTION: today's `ci.yml` does not run them (repo not read). If it does, this finding falls for those folders.
- Fix: E7-T3 item 8: "The `iac` job also runs `python -m pytest tests/infra` and, in each `terraform/*/` directory with `*.tftest.hcl` files, `terraform test`. No AWS credentials." Criterion: "Given a failing test in `tests/infra/`, then the `iac` job fails (`tests/ci/test_ci_workflow.py::test_iac_runs_infra_tests`)." E4-T9: "`backend-integration` runs `pytest warehouse/dbt/tests tests/infra/test_warehouse_tf.py`", with a `tests/ci` criterion. E8-T25: "CI runs `tests/load/test_stub_openai.py` and `test_run.py` in the `compose` job."

## MAJOR: E8

### O3. `erase` and `erasure-replay` lack settings (E8-T13)
- Ticket `T8/E8-T13:23`: "the DB settings of `migrate`, `PERSIST_BUCKET` = the E8-T9 bucket, secrets `KONG_LLM_API_KEY` and `VALKEY_URL`".
- Arch `A/05-1` 5.15 step 3: "delete `bronze/`, `silver/`, `quarantine/` objects ... and rebuild gold"; step 4: "Athena `corpus_stats` shows 0". E8-T23 also starts a worker from this definition.
- Fix: replace that text with "every environment value and secret of the prod `worker` service (E7-T11 item 2 with `ENV_PROFILE=prod`: `ENV_ID`, DB settings with `fa_worker`, bucket names, `PERSIST_BUCKET` = the E8-T9 bucket, `ATHENA_WORKGROUP`, Langfuse, `VALKEY_URL`, `KONG_LLM_API_KEY`, `KONG_LLM_BASE_URL=https://<kong_internal_name>/llm`) and `ERASURE_HASH_SALT` (I5)". Add these names to the criterion at `:33`.

### O4. The worker has no grant on the Langfuse counter (E8-T5)
- Ticket `T8/E8-T5:22`: "0003 already grants `SELECT, INSERT, UPDATE` to `fa_app` ... so no migration is needed."
- Arch `A/05:66` has `langfuse_usage` only in the `fa_app` row; `A/13` 13.5: the worker "scores with the calibrated judge ..., writes Langfuse scores". Reviewer: confirmed at `A/05:49` and `:66`.
- Fix: "Add a migration that grants `SELECT, INSERT, UPDATE` on `langfuse_usage` to `fa_worker`" (same line in the arch 05 `fa_worker` row and at `A/05:49`). Criterion: "Given a migrated DB, when connected as `fa_worker`, then one flush and `export_state()` succeed and `DELETE` is refused."

### O5. The load test stub has no image, address or network rule (E8-T25)
- Ticket `T8/E8-T25:23`: "the stub runs as its own Fargate task in the VPC and Kong's upstream (`OPENAI_UPSTREAM_URL`, E2-T2) points to it". P/epic/E2-llm-gateway/tickets/E2-T2 `:24`: "(ASSUMPTION: test stub only, never set in AWS)".
- Arch `A/08-security-and-privacy.md:58`: "| kong | 8000, 8100 from the internal ALB | 443 |"; `A/07-scaling-failure-modes-and-recovery.md:90`: "against a stub OpenAI".
- Fix, item 2, add: "The stub runs from the `fa-api` image (add `tests/load/stub_openai.py` to it; ASSUMPTION). With `load_test=true`, `terraform/app/` makes its task definition, a one-task service, a log group, roles and a stable name (ECS service discovery, ASSUMPTION); `terraform/core/` makes its security group (inbound from `kong`) and the `kong` outbound rule for its port. `OPENAI_UPSTREAM_URL` is set only with `load_test=true`." E2-T2 note: "never set in AWS, except in the load test (E8-T25)". Criterion: "Given the prod plan with `load_test=false`, then there is no stub resource, no extra rule and no `OPENAI_UPSTREAM_URL`; with `true`, all are there." Reviewer: rules.md keeps all roles, security groups and log groups in `core`, so put the stub's role and log group there too.

## MINOR (exact fix text is in the checker report of the id)
| Id | Where | Fix in short |
|---|---|---|
| S2 | E7-T18:8 | remove the doubled `E7-T14` |
| S3 | E7-T12:8 | add `E7-T11` to `depends_on` |
| S4 | E7-T19:8 | add `E7-T14` |
| S5 | E8-T10:8 | add `E7-T16` |
| S6 | E8-T10:6 | size S |
| S7 | E8-T12:39 | say that it removes the `profile=prod` precondition and test case of E7-T6 |
| S8 | E7-T13:31 | "E8-T10 fills it" |
| S9 | E7-T8:38, P/epic/v2-ticket-map.md:57 | the ALB is E7-T10 |
| S10 = O6 | P/epic/plan.md:38, 40, 228 | add E7-T22; "14 alarms"; add the rollback drill E8-T26; add E7-T7 |
| S11 = C7 | A/16:16, 26, 49, 59 | correct the ticket column |
| S12 = C5 | A/13:54 | the DE and FR arm does not run |
| I11 | E7-T11, E7-T24 | family `fa-<env_id>-<name>` (env-down deregisters by it) |
| I12 | E7-T9:35 | `smoke-ledger-check` needs a `command` |
| I14 | E7-T3:21, 32 | `-lock=false` for `plan-ro`; `terraform/` exists after E4-T9 |
| I16 | E7-T9:19 | "E8-T13 adds `erase` and `erasure-replay`" |
| I17 | E7-T13 | destroy by hand until E7-T16 exists; give the order |
| O7 | E8-T13 | log groups for `erase`, `erasure-replay`, `tenant-create`, `user-create` |
| O8 | E8-T20 | `user-create` gets the three `COGNITO_*` values |
| O9 | E8-T22 | commit `cutover = true` after the first cutover |
| O10 | E8-T23 | grant to delete `fa-drill-*`; new resource address for the import |
| O11 | E8-T3, T15, T16 | one setting: `ENV_PROFILE`, not `APP_PROFILE` |
| O12 | E8-T25 | the `API_WORKERS=2` check needs a 2 vCPU task |
| C4 | A/16:56 | path `backend/src/ops/cognito_user.py` |
| C6 | A/16:16 | root `.dockerignore`, E4-T9 |
| C8 | E5-T13, E7-T21 | a criterion for the prompt revert and for the Terraform runbook row (15.5) |
| C9 | E8-T12:32 | a criterion for the prod pool, buckets, cluster and warehouse |
| C10 | A/14:39 | the job is `kong-config` |

## Not checked
- The FinAdvisor repo: what `ci.yml`, `config.py` and migration 0003 do today. This matters for I1, I3 and C1.
- GitHub and AWS. E0 to E6 tickets were searched, not read in full. `decision-logs.md` was read only in part.
- The fix texts were not tested against each other. I1, I3, I4, I5 and O3 change the same env-list criteria (E7-T9:66, E7-T11, E8-T13:33): one writer must apply them together, then a checker must run again.
