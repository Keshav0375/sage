---
key: "E8-T13"
title: "Terraform prod core: secrets, roles, jobs and the schema-check schedule"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T7", "E7-T9", "E7-T15", "E8-T12"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/07-scaling-failure-modes-and-recovery.md#backup-restore-and-tombstone-replay", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/16-everything-as-code.md#162-what-is-code"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The prod `core` stack has the secrets and the task roles, and the `jobs` stack has the erasure jobs and a daily `schema-check` that reports a failure.

## Description
For: prod profile. The demo works without this ticket. Why: secrets stay out of the repo and the state (08 8.4), and a restore needs the erasure jobs (14.8.2).

1. SSM SecureString parameters with the names of E7-T6, with prod OpenAI project keys. No value is a Terraform random value as in the demo: the DB passwords, the RDS master password, `SMOKE_USER_PASSWORD` and the Valkey password, like the keys, come from GitHub `prod` environment secrets and are written as write-only arguments (`value_wo` with a version); no `random_password` with `profile=prod`, except for the secret header below. So the value is not in state and the `plan-ro` drift plan needs none (ASSUMPTION of 16.3; this ticket proves it). `VALKEY_URL` = `rediss://<user>:<password>@<primary endpoint>:6379`. The `SMOKE_USER_PASSWORD` name is as E7-T6 (ASSUMPTION); E8-T18 and E8-T20 read it (15.6). Exception (8.4): `core` itself makes the CloudFront secret header.
2. Roles in `core` (8.3): a task role and an execution role per service (`api`, `kong`, `worker`) and per job family. `kong`: no AWS API grants. `api`: S3 read on `silver/`, `xray:PutTraceSegments`, read on `erasure/replay-done/*` in the persist bucket, no S3 write. `worker` task role and `ingest` job task role: `xray:PutTraceSegments` (`worker` only), S3 read/write on `bronze/`, `silver/`, `quarantine/`, `events/`, write of erasure tombstones under `erasure/tombstones/`, Athena and Glue on the env workgroup, read/write on the persist caches. Erasure run-task role: the worker grants plus `s3:DeleteObjectVersion` on the env buckets, and read, write and list on `erasure/tombstones/` and `erasure/replay-done/`. Ops job role: `cognito-idp:AdminCreateUser`, `AdminSetUserPassword`, `AdminGetUser` and `ListUsers` on the prod pool (the last two ASSUMPTION, needed by 16.2). Also the EventBridge run role of the daily `schema-check`: `ecs:RunTask` for that definition and `iam:PassRole` for its two roles, nothing else. The schedule is item 4. Also in `core`: a log group `/fa/<env_id>/<family>` with 30 days retention for `erase`, `erasure-replay`, `tenant-create` and `user-create`.
3. Job definitions `erase` (`python -m src.erasure run`, E7-T23) and `erasure-replay` (`python -m src.erasure replay`, E8-T8) in `terraform/jobs/`, not in `core` (names and stack are ASSUMPTION): api image, job container only, `entryPoint` `["python","-m"]`; `command` of `erase` `["src.erasure","run"]` and of `erasure-replay` `["src.erasure","replay"]`; a caller that adds arguments passes the whole list (for `erase`: `["src.erasure","run","--tenant",T,"--doc-key",K]`, `T` the tenant id, `K` the `doc_key`, E7-T23), DB login `fa_worker`, the DB settings of `migrate`, `PERSIST_BUCKET` = the E8-T9 bucket, secrets `KONG_LLM_API_KEY` and `VALKEY_URL`, the erasure run-task role (E8-T23 also runs a one-off worker from `erasure-replay`).
4. **Daily schema check** (prod only, in `terraform/jobs/`): an EventBridge schedule runs `jobs schema-check` (E7-T15) daily with the run role from `core` (item 2) and the schema image. An EventBridge rule on ECS task STOPPED with a non-zero exit code of that family sends to the SNS topic of the prod `bootstrap` stack (E8-T9) (ASSUMPTION on the mechanism).

Failure: a failed daily `schema-check` changes nothing and sends one message to the SNS topic.

Out of scope: the database and Valkey (E8-T12), the services (E8-T15), the workflow that applies `core` (E8-T14), restore grants and the drill (E8-T23).

## Acceptance criteria
- [ ] Given a prod plan made with marker secret values, then no marker is in the plan JSON, every `aws_ssm_parameter` except the secret header uses `value_wo` (also `SMOKE_USER_PASSWORD`), there is no `random_password` other than the secret header, and `VALKEY_URL` is a SecureString built with `rediss://` (`test_core_prod_plan.py::test_secrets_write_only`).
- [ ] Given the prod plan JSON, then each role has the grants of item 2 and no more for S3, `api` cannot write `erasure/replay-done/*`, `api` and `worker` have `xray:PutTraceSegments` and `ingest` and `kong` do not, the ops job role has `AdminCreateUser`, `AdminSetUserPassword`, `AdminGetUser` and `ListUsers` on the prod pool, and the schedule role allows only `ecs:RunTask` and `iam:PassRole` (`test_core_prod_plan.py::test_task_roles`).
- [ ] Given the prod plan JSON, then `core` has a log group `/fa/<env_id>/<family>` with 30 days retention for `erase`, `erasure-replay`, `tenant-create` and `user-create` (`test_core_prod_plan.py::test_job_log_groups`).
- [ ] Given the prod `jobs` plan JSON, then task definitions `erase` and `erasure-replay` exist with `PERSIST_BUCKET`, secret `VALKEY_URL`, no `kong` container and the erasure role, both have `entryPoint` `["python","-m"]`, and the `command` of `erase` is `["src.erasure","run"]` (`tests/infra/test_jobs_prod_plan.py::test_erasure_tasks`).
- [ ] Given the `jobs` plan JSON, then prod has one daily schedule with its target and run role, and the failure rule with the SNS target; demo has none (`tests/infra/test_jobs_prod_plan.py::test_schema_check_schedule`).

The real apply checks of `core` run in E8-T14. E8-T18 applies `jobs` for the first time. E8-T21 checks the real failure message.
