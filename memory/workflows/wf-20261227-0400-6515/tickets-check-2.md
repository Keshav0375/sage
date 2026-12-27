# Tickets check 2: can E7 be built T1 to T24 in number order? (skeptic, 2026-12-27)

Verdict: **disproved as written**. The number order holds (no criterion needs a higher-numbered ticket), but 1 BLOCKER and 9 MAJOR
defects stop `env-up`, `env-down`, a rotation or an eval run, or leave a criterion that cannot run.

Short paths: `T/` = `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/`,
`A/` = `/Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/`. Findings give the full path.
Not checked: the FinAdvisor repo (out of scope), so what `config.py`, the migrations and the E4 code do today is inferred from tickets.

## 1. Walks

"First?" = the builder ticket has a lower number than the user (E0 to E6 count as lower). "no: Ix" points to a finding.

### (a) First demo env-up from an empty account

| # | Step | Builds it | Uses it | First? |
|---|---|---|---|---|
| 1 | State bucket, ECR `fa-api`/`fa-kong`, OIDC roles, budgets (laptop) | E7-T3 | all workflows | yes |
| 2 | GitHub environment `demo` | E7-T4 (manual secrets, 16.4 step 4) | E7-T13 | yes |
| 3 | Preflight: registry, Budgets, ledger `mtd`, prod guard | E7-T13 (E2-T11) | E7-T13 | yes (needs `s3:ListBucket`, I2) |
| 4 | Images, `images.json` | E7-T13 (E7-T8, E4-T9 build context) | E7-T13, E7-T21 | yes |
| 5 | `core`: VPC, RDS, buckets, pool, SSM, cluster, Glue/Athena | E7-T6, E4-T9 | E7-T7, T9, T11, T12 | yes; bucket names no: I3; salt never built: I5 |
| 6 | `core`: roles, security groups, log groups | E7-T7 | E7-T9, T11, T24 | yes; grants no: I2 |
| 7 | `core`: ALBs, rules, secret header, target groups | E7-T10 | E7-T11, T12 | yes |
| 8 | `edge`: CloudFront, WAF, SPA bucket, app client, domain | E7-T12 | E7-T13, T18 | yes |
| 9 | `jobs` stack | E7-T9 | E7-T13 | yes |
| 10 | `migrate` | E7-T9 (command E0-T9) | E7-T11 built env, E7-T13 | **no admin login: I1** |
| 11 | `seed` (tenants, users, budgets) | E4-T10, E7-T13 | E7-T14 | yes |
| 12 | Cognito users | E7-T14 | E7-T18, T19, T22 | yes |
| 13 | Ledger import | E2-T11, E7-T9 | E7-T13 | yes; S3 grant no: I2 |
| 14 | `schema-check` (added later) | E7-T15 | E7-T21 | yes |
| 15 | Ingest `s2`, `firms`, dbt | E4-T2, E4-T9, E4-T10, E7-T9 | E7-T18 | yes; gold/results location no: I3 |
| 16 | `app` | E7-T11 | E7-T13 | yes |
| 17 | SPA upload | E3, E7-T13 | E7-T21 (zip reuse) | yes |
| 18 | Smoke (first version, then full) | E7-T13, then E7-T18 | E7-T14, T18 | yes |
| 19 | Manifest, registry `up` | E7-T14 | E7-T16, T21 | yes |

### (b) Failed deploy with rollback

| # | Step | Builds it | Uses it | First? |
|---|---|---|---|---|
| 1 | Last good manifest `releases/<env_id>.json` | E7-T14 | E7-T21 | yes |
| 2 | `_deploy` inputs, `new:<run id>` from `images.json` or gate report | E7-T13, E7-T19 | E7-T21 | yes |
| 3 | `jobs` apply, `migrate`, `schema-check`, schema image file | E7-T9, T15, T21 | E7-T21 | yes (I1, I7) |
| 4 | `kong`, `api`, `worker` applies, one image variable each | E7-T11 | E7-T21 | yes (demo `worker` = `api` service, I15) |
| 5 | First smoke hook, then question check + `smoke-ledger-check` | E7-T21, then E7-T22 | E7-T22 | yes (I12) |
| 6 | SPA previous zip | E7-T13 | E7-T21 | yes |
| 7 | Roll back SPA, worker, api, kong, then `jobs` | E7-T21 | E7-T22 drill | yes |
| 8 | Old revisions stay ACTIVE (`skip_destroy`) | E7-T9, T11 | E7-T22 | yes |

### (c) Key rotation (`manifest=current`)

| # | Step | Builds it | Uses it | First? |
|---|---|---|---|---|
| 1 | New value in GitHub secrets (manual) | E7-T4 environment | E7-T13 `30-infra` | yes |
| 2 | `.../v2` SSM parameter from the version list | E7-T6 | E7-T21, T22 | yes; `KONG_LLM_API_KEY_NEXT` not passed by `30-infra`: I4 |
| 3 | Execution role reads `v1` and `v2` | E7-T7 | E7-T21 | yes |
| 4 | Task definition selects the current version | **no ticket** | E7-T21, T22 | **no: I4** |
| 5 | Kong accepts both consumer keys | E2-T2 (image), **no ticket in ECS** | E7-T21 runbook | **no: I4** |
| 6 | `_deploy current` (`apply -replace`) and smoke | E7-T21, T22 | E7-T22 | yes |
| 7 | Revert the parameter name, apply, smoke | E7-T21 runbook | E7-T22 | yes if I4 is fixed |

### (d) env-down and sweep

| # | Step | Builds it | Uses it | First? |
|---|---|---|---|---|
| 1 | Prod guard, `infra/accounts.json` | E7-T13 | E7-T16, T20 | yes |
| 2 | Ledger export through `ledger-import` run-task | E7-T9, E2-T11 | E7-T16 | yes; S3 grant no: I2 |
| 3 | Desired count 0 | E7-T11 | E7-T16, T20 | yes |
| 4 | Destroy `app`+`jobs`, `edge` in parallel | E7-T9, T11, T12 | E7-T16 | yes; SPA bucket not empty: I8 |
| 5 | Deregister by family name | E7-T9 names; **T11, T24 name none** | E7-T16 | partly: I11 |
| 6 | Empty versioned buckets | E7-T6 (versioning not stated, I3), E7-T16 | E7-T16 | yes |
| 7 | Destroy `core` (ALBs, RDS, Athena, VPC) | E7-T6, T7, T10, E4-T9 | E7-T16 | Athena workgroup: I8 |
| 8 | Registry `destroyed`, sweep, `cost-check` | E7-T16 (tags E7-T3, T6) | E7-T16, T20 | yes |
| 9 | TTL reaper | E7-T20 (E7-T2) | env-down | yes |

## 2. Criteria against number order

All 24 E7 tickets were read in full. No criterion needs a higher-numbered ticket.

| Tickets | Result |
|---|---|
| T1, T2, T4, T5, T8, T10, T15, T17, T19 to T24 | testable with lower tickets (T24/T15 clash later: I7; T19 live login: I6; T22 rotation: I4) |
| T3, T6, T12, T14, T16, T18 | testable; built-env checks use stacks built by hand or lower tickets (T16 live run fails on I8, T13/T16 on I2) |
| T7 | the `psql` criterion has no client that can reach RDS (I9); one IAM criterion contradicts the text (I10) |
| T9 | testable (`ingest --help` run needs only core, images, a dummy client id) |
| T11, T13 | the built-env and live criteria cannot pass: `migrate` cannot log in (I1) |

## 3. Findings

### I1 BLOCKER: the first `migrate` has no database login
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T9-terraform-jobs-stack.md:29`
  "`migrate` | `fa_owner`; the first run needs the RDS admin, the login that E7-T7 chose"
- same file `:46-47`: "`DB_PASSWORD` (of that user)"; `migrate` adds only "`FA_OWNER_PASSWORD`, `FA_APP_PASSWORD`, `FA_WORKER_PASSWORD`, `FA_EVAL_PASSWORD`"; `:66` asserts the lists are equal to this.
- `T/E7-T7:44`: "`migrate` also reads the RDS master password, because the first migrate runs as the RDS admin". No master user name or password is in any env list; T7 "chose" no login name; T6 outputs none.
- Arch `A/05-data-model-and-storage.md` 5.4: "`fa_owner` ... NOCREATEROLE, so the first migrate runs as the RDS admin".
- Why: every demo env is empty, so `fa_owner` does not exist when `migrate` connects with `DB_USER=fa_owner`. E0-T9 runs Alembic as the configured `DB_USER`. T11's built env and T13's `env-up` fail here.
- Refutation tried: a master user named `fa_owner` is excluded by "NOCREATEROLE" and by T6 listing a master password apart from the role passwords.
- Fix:
  - T6 item 2, add: "The master user name is `fa_admin` (ASSUMPTION), a `core` output."
  - T9 table row: "`migrate` | RDS master user (`DB_USER` = the `core` output, `DB_PASSWORD` = the master password); it creates `fa_owner` and the other roles from the `FA_*_PASSWORD` values".
  - T9 `:63` criterion: "only `migrate` reads the master password; `migrate`, `seed`, `tenant-create`, `user-create` read the `fa_owner` password".
  - T24 item 2, add: "`reindex-owner-steps` connects as `fa_owner` with `FA_OWNER_PASSWORD`, not with `DB_USER`."

### I2 MAJOR: T7 grants miss S3 access that later steps need
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T7-terraform-core-iam-and-log-groups.md:38-43`: grants are listed for exec, `kong`, api part, "worker part and ingest", erasure drill and `seed` only. The roles of ledger export, ledger import and reindex drill get nothing. The erasure drill gets "`s3:DeleteObjectVersion` on the env buckets" only.
- Users: T16 `:31` export "`run-task` of the `ledger-import` task definition" writes `ledger/`; T13 and T19 import read it; T24 reindex "build generation 2 from the embedding cache"; T23 `:24` "delete the bronze-cache and embedding-cache entries in the persist bucket".
- Arch `A/08-security-and-privacy.md` 8.3: "job roles (...) each job family has its own task role and execution role" (no S3 grant either: the gap starts there). `A/05-1` 5.15 step 5: "the bronze cache and embedding cache entries for the subject are deleted too".
- Also: without `s3:ListBucket`, a missing object returns AccessDenied, not NoSuchKey (https://docs.aws.amazon.com/sdk-for-python/v4/guide/s3-errors.html). E2-T11 `:52`: "a missing object is 0; any other error exits 1", so the first preflight and import fail. The cache keys are `embeddings/...` (E2-T6), while T3 names a `persist/` prefix.
- Effect: `40-migrate-seed` import is denied; `env-down` stops at step 1 before any destroy.
- Fix: T7 item 2, add: "ledger import (the one definition does export and import; drop the separate ledger export role): get and put on `ledger/*` of the persist bucket, `s3:ListBucket` on it; reindex drill: get and put on `embeddings/*`; erasure drill: also `DeleteObject`, `DeleteObjectVersion`, `ListBucketVersions` on the cache prefixes of the persist bucket; `s3:ListBucket` for every role that reads an object that may not exist. The cache prefixes are `embeddings/` and the bronze-cache prefix of E4-T3." Add to the IAM criterion: "the ledger import role can get and put `ledger/*`". T3 item 3: `env-admin` also lists the bootstrap bucket.

### I3 MAJOR: the env buckets are built under names that no job or service receives
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T6-terraform-core-stack.md:27`: "Env S3 buckets for bronze, silver, quarantine and events, and the CloudFront log bucket ... All: Block Public Access, TLS-deny."
- `T/E7-T9:49` ingest gets "`BRONZE_BUCKET`, `PERSIST_BUCKET`, `ATHENA_WORKGROUP`"; `T/E7-T11:32` worker gets "`BRONZE_BUCKET`, `ATHENA_WORKGROUP`". No ticket names a variable for silver, quarantine or events. No ticket builds `gold/` (E4-T9 `:22` writes it) or an Athena result location.
- Arch `A/05-data-model-and-storage.md:11`: "S3, versioned, encrypted (D11) | `bronze/{sha256}` immutable raw; `silver/` ...; `quarantine/`; `events/` outbox batches; `gold/` Parquet".
- Effect: either three buckets stay empty and the grants point at the wrong names, or silver/events have no bucket; dbt cannot write gold; T23 needs object versions that nothing turns on.
- Fix (the E4 tickets name only `BRONZE_BUCKET`, so one bucket is the smallest change; verify against `config.py`): T6 item 3: "One env data bucket with the prefixes `bronze/`, `silver/`, `quarantine/`, `events/`, `gold/`, `athena-results/`; versioned, SSE-S3, Block Public Access, TLS-deny. Its name is `BRONZE_BUCKET`." T7: add `gold/` and `athena-results/` to the worker and ingest grants. E4-T9 item 4: the workgroup's result location is `athena-results/` of that bucket (variable). If `config.py` already has one variable per bucket, keep four buckets and add the variables to the T9 and T11 lists instead.

### I4 MAJOR: a key rotation cannot be done with the task definitions of T9 and T11
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T11-terraform-app-stack.md:37`: "Secrets: `OPENAI_API_KEY` (chat project), `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`." `T/E7-T9:40` the same for the sidecars. `T/E7-T9:66` and `T/E7-T11:52` require the lists to be exactly these.
- `T/E7-T21:32` runbook: "for the consumer key `KONG_LLM_API_KEY`, Kong accepts both keys first". `T/E7-T8:33`: "The second consumer credential from `KONG_LLM_API_KEY_NEXT` (E2-T2) stays." Nothing gives it to a container. T13 `30-infra` (`:25`) passes no `KONG_LLM_API_KEY_NEXT`.
- Arch `A/06-interfaces-and-contracts.md` 6.6: "`KONG_LLM_API_KEY_NEXT` (kong containers, optional: the second consumer credential during a rotation)" and "A rotated secret gets a **new** SSM parameter name ..., then a new task definition".
- Also: T9 and T11 have no variable that selects `v1` or `v2`, and T6 does not say which value each version holds (one `TF_VAR` for both would overwrite `v1`).
- Fix: T6 item 5: "A map `secret_versions` (name to live versions) and `secret_current` (name to version) are variables and `core` outputs; each version has its own `TF_VAR` value." T9 and T11: "secret ARNs use `secret_current`; a `kong` container also gets `KONG_LLM_API_KEY_NEXT` when that parameter exists". T13 item 4: pass `KONG_LLM_API_KEY_NEXT`. Extend the two list criteria with "with `KONG_LLM_API_KEY_NEXT` set, each `kong` container has it".

### I5 MAJOR: the erasure hash salt is used and never created
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T23-erasure-ledger-proof-drill.md:21`: "ASSUMPTION: the hash salt is a secret that survives a database restore."
- T6 item 5 (SSM list), T7, T9 `:46-50` (ingest list, "exactly"), T11 and T24 hold no salt. The write guard runs in `ingest`; the erase runs in `erasure-drill`.
- Arch `A/05-1` 5.15 step 1: "salted hash of `doc_key` and `sha256` ...; a write guard in the ingest path reads it".
- Effect: after T23, ingest or the drill fails to boot in a real env, or hashes with an empty salt. No T23 test sees it.
- Fix: T23, add: "`ERASURE_HASH_SALT` (name ASSUMPTION): T23 adds the SSM SecureString to `terraform/core/` (random in the demo; E8-T13 takes it from a GitHub `prod` secret), the secret to the `ingest` definition of `terraform/jobs/` and the exec-role grant; it updates `test_container_env`." T24 item 3: the erasure drill gets it too.

### I6 MAJOR: `eval-rw` cannot log in as the eval user
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T19-release-gate-eval-run-workflow.md:21`: "The run logs in as a user of the `eval` tenant". `:32`: "Out of scope: Terraform/OIDC roles".
- `T/E7-T12:30`: the only password flow is "`ALLOW_ADMIN_USER_PASSWORD_AUTH`" (an IAM-signed call).
- `T/E7-T3:29`: the `eval-rw` list is run-task, PassRole, logs, env report, "the smoke user", `evals/`, ledger export. No `cognito-idp:AdminInitiateAuth`.
- Arch `A/08` 8.3 `eval-rw` row has the same list; 14.5 row 2 needs "target `env` against the live URL".
- Fix: T3 item 3, `eval-rw`, add: "`cognito-idp:AdminInitiateAuth` on user pools tagged with an env, and `ssm:GetParameter` on the smoke user password parameter of an env." Add both to `test_oidc_roles`. State the same in arch 08 8.3.

### I7 MAJOR: after the reindex drill, `schema-check` fails every later deploy on that env
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T15-jobs-schema-check.md:22`: "columns (...) and indexes (`pg_get_indexdef`)"; `:29` exit 1 on a difference.
- `T/E7-T24:25`: "`owner_sql` (register the generation row, build its HNSW index)"; the drill rolls back and "retires nothing", so the generation 2 index stays.
- Arch `A/05-1` 5.14: "its own partial HNSW index ... written by migrations or by `owner_sql`"; "keep the old generation for rollback". 15.6: `_deploy` runs `schema-check` before `kong`.
- Effect: `deploy-demo` after a drill, and in prod every `deploy-prod` and the daily check after a real flip, are red.
- Fix: T15 item 1: "indexes, without the per-generation HNSW indexes of `chunks` (made by `owner_sql`)". Add the criterion: "after `reindex-owner-steps --gen 2`, `jobs schema-check` exits 0".

### I8 MAJOR: `env-down` fails on the SPA bucket and on the Athena workgroup
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T16-env-down-and-sweep.md:22-23`: "3. Destroy `app` and `jobs`; destroy `edge` in parallel ... 4. Delete S3 object versions"; `:42` tests this order.
- The SPA bucket is in `edge` (`T/E7-T12:23`), is filled by `70-frontend`, and no ticket sets `force_destroy`. A bucket with objects cannot be deleted.
- E4-T9 `:26` sets no `force_destroy` on the workgroup, and ingest has run queries in it. Athena deletes a workgroup with query executions only with `RecursiveDeleteOption` (https://docs.aws.amazon.com/athena/latest/APIReference/API_DeleteWorkGroup.html).
- Arch 14.6 step 4: "do not rely on `force_destroy` alone" (it assumes `force_destroy` is set).
- Fix: T12 item 1: "The SPA bucket has `force_destroy = true`." E4-T9 item 4: "`force_destroy = true` on the workgroup."

### I9 MAJOR: the T7 `psql` criterion cannot be run
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T7-terraform-core-iam-and-log-groups.md:54`: "Given a real apply in a scratch env, then `psql -c \"CREATE EXTENSION vector; ...\"`".
- `T/E7-T6:26`: private subnets, "not public"; T7 `:34` `rds` inbound "5432 from `api`, `worker`, `jobs`". No task definition exists before T9, and no bastion is in any ticket.
- Arch 14.4: "2 private for RDS only, no NAT".
- Refutation tried: a CloudShell VPC environment in the `jobs` group could work, but no ticket says so and it is a hand step.
- Fix: delete the criterion from T7. Add to T11 (which already runs `migrate` by hand): "after `migrate`, the log of the `migrate` task shows `pgvector` 0.8.1 or higher".

### I10 MAJOR (small): a T7 IAM criterion contradicts the shared demo role
- `T/E7-T7:38`: "The demo `api` and `worker` share one task role (the union)"; `:40` api part "no S3 write"; `:52` criterion "no role of `api` can write S3".
- Arch 08 8.3: "demo shared task role | the union of `api` and `worker`".
- The only role the demo `api` has can write S3, so the test fails or is empty. The shared role also has no family name.
- Fix: `:52`: "the shared role `fa-<env_id>-app-task` (ASSUMPTION) writes S3 only under the worker prefixes of item 2; `kong` has no policy; ...". E8-T13 keeps the "api cannot write" test for prod.

### MINOR
- I11 `T/E7-T11:25,36` and T24 name no task family; T16 `:22` deregisters "by family name". Add "family `fa-<env_id>-<name>`" to both.
- I12 `T/E7-T9:35` `smoke-ledger-check` has no `entryPoint` or `command`; a run-task cannot override `entryPoint`, and T22 does not edit `terraform/jobs/`. Give it `command` `["jobs","smoke-ledger-check"]` and let T22 add the subcommand.
- I13 `T/E7-T14:23` "add `COPY scripts`": the build context is the repo root, so this copies the root `scripts/`. Write `COPY backend/scripts scripts`.
- I14 `T/E7-T3:32` `bootstrap.yml` plans with `plan-ro`: with a lock file it needs `-lock=false` (T4 `:27` has it). `T/E7-T3:21` "`terraform/` does not exist": E4-T9 has created `terraform/core/warehouse.tf` by then; T5's wider `iac` job validates that lone file, so it must declare what it references.
- I15 `T/E7-T21:26`: in the demo there is no `worker` service; the `worker` step redeploys the `api` service. Say so.
- I16 `T/E7-T9:19` quotes the arch `jobs` row without "`erase` and (prod) `erasure-replay`" (14.4). Only E8-T13 builds `erase`; the demo has none. Say "E8-T13 adds them".
- I17 T13 to T15 run real `env-up` before `env-down` exists (T16). Add one line to T13: destroy by hand, in the order `app`, `jobs`, `edge`, `core`, then deregister.

## 4. Hidden assumptions
- The E0/E1 code reads bucket, salt and admin settings the way the tickets' "exactly" lists say; nobody checked it against the repo.
- The tagging sweep and "destroy" work with no `force_destroy` anywhere.
- The `env-admin` role is wide enough for run-task, log reads, Budgets, Resource Explorer and Cognito admin login; T3 and arch 08 list only create, destroy, state, ledger and ECR.

## 5. Most dangerous problem
I1: the first `migrate` cannot log in, so no demo env ever comes up, and the plan tests stay green.
