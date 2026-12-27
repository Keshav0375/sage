---
key: "E8-T12"
title: "Terraform prod core: network, RDS Multi-AZ, Valkey, secrets and roles"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T6", "E7-T10", "E8-T9"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/07-scaling-failure-modes-and-recovery.md#prod-topology", "deep-dive/07-scaling-failure-modes-and-recovery.md#database-size-and-connections", "deep-dive/07-scaling-failure-modes-and-recovery.md#backup-restore-and-tombstone-replay", "deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The `core` stack with `profile=prod` creates the prod network, a Multi-AZ database with backups, a replicated Valkey, the secrets and the task roles.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): "RDS PostgreSQL Multi-AZ with backups (14.8.2); ElastiCache for Valkey, primary + replica". 14.8.2: "Prod backups: 14 days, deletion protection, final snapshot."

Build the `prod` values of `terraform/core/` (variable `profile` from E7-T6). New variable `load_step` (`L1` default, `L2`, `L3`):

| | L1 | L2 | L3 |
|---|---|---|---|
| RDS class | db.t4g.medium | db.m7g.large | db.m7g.xlarge |
| Storage GB (ESTIMATE) | 50 | 100 | 400 |
| Valkey node | cache.t4g.micro | cache.t4g.small | cache.t4g.medium |

1. Network, 2 zones, 3 subnet types: public subnets for the public ALB and one NAT gateway per zone; private app subnets for services, jobs and the internal ALB; private data subnets for RDS and Valkey. S3 gateway endpoint, no interface endpoints. No task has a public IP. Security groups as the 8.3 table: public ALB 443 from the CloudFront prefix list only; api 8000 from the public ALB; internal ALB 443 from api, worker and jobs; Kong 8000 and 8100 from the internal ALB; RDS 5432 and Valkey 6379 from api, worker and jobs; worker and jobs take no inbound. The ALBs of E7-T11 go in the public and private app subnets (their HTTPS listeners are E8-T14).
2. RDS PostgreSQL 17.12: Multi-AZ, storage autoscaling on (maximum 2x the start size, ASSUMPTION), encrypted, not public, `rds.force_ssl=1`, `backup_retention_period=14`, `deletion_protection=true`, `skip_final_snapshot=false` with a final snapshot name, `delete_automated_backups=false`, Terraform `prevent_destroy`. No RDS Proxy (our session setting pins connections).
3. ElastiCache for Valkey: replication group, cluster mode off, 1 primary and 1 replica in 2 zones, automatic failover, TLS required, encryption at rest, one RBAC user, `maxmemory-policy volatile-lru`. Not serverless.
4. SSM SecureString parameters with the names of E7-T6, with prod OpenAI project keys. No value is a Terraform random value as in the demo: the DB passwords, the RDS master password, `SMOKE_USER_PASSWORD` and the Valkey password, like the keys, come from GitHub `prod` environment secrets and are written as write-only arguments (`value_wo` with a version); no `random_password` with `profile=prod`, except for the secret header below. So the value is not in state and the `plan-ro` drift plan needs none (ASSUMPTION of 16.3; this ticket proves it). `VALKEY_URL` = `rediss://<user>:<password>@<primary endpoint>:6379`. The `SMOKE_USER_PASSWORD` name is as E7-T6 (ASSUMPTION); E8-T18 and E8-T20 read it (15.6). Exception (8.4): `core` itself makes the CloudFront secret header.
5. Cognito pool, env buckets (with the CloudFront log bucket), ECS cluster, Glue database, Athena workgroup and log groups as demo; log retention 30 days. `core` has no task definition.
6. Roles in `core` (8.3): a task role and an execution role per service (`api`, `kong`, `worker`) and per job family. `kong`: no AWS API grants. `api`: S3 read on `silver/`, `xray:PutTraceSegments`, read on `erasure/replay-done/*` in the persist bucket, no S3 write. `worker` task role and `ingest` job task role: `xray:PutTraceSegments` (`worker` only), S3 read/write on `bronze/`, `silver/`, `quarantine/`, `events/`, write of erasure tombstones under `erasure/tombstones/`, Athena and Glue on the env workgroup, read/write on the persist caches. Erasure run-task role: the worker grants plus `s3:DeleteObjectVersion` on the env buckets, and read, write and list on `erasure/tombstones/` and `erasure/replay-done/`. Ops job role: `cognito-idp:AdminCreateUser`, `AdminSetUserPassword`, `AdminGetUser` and `ListUsers` on the prod pool (the last two ASSUMPTION, needed by 16.2). Also the EventBridge run role of the daily `schema-check`: `ecs:RunTask` for that definition and `iam:PassRole` for its two roles, nothing else. The schedule itself is in E8-T16.
7. Job definitions `erase` (`python -m src.erasure run`, E7-T23) and `erasure-replay` (`python -m src.erasure replay`, E8-T8) in `terraform/jobs/`, not in `core` (names and stack are ASSUMPTION): api image, job container only, `entryPoint` `["python","-m"]`; `command` of `erase` `["src.erasure","run"]` and of `erasure-replay` `["src.erasure","replay"]`; a caller that adds arguments passes the whole list (for `erase`: `["src.erasure","run","--tenant",T,"--doc-key",K]`, `T` the tenant id, `K` the `doc_key`, E7-T23), DB login `fa_worker`, the DB settings of `migrate`, `PERSIST_BUCKET` = the E8-T9 bucket, secrets `KONG_LLM_API_KEY` and `VALKEY_URL`, the erasure run-task role (E8-T23 also runs a one-off worker from `erasure-replay`).

Failure: Valkey down never fails a turn (04 4.13); a zone loss fails over to the standby (RTO target 1 to 2 min, not measured).

Out of scope: the services (E8-T15), alias records, HTTPS listeners and the workflow that applies this (E8-T14), restore grants and the drill (E8-T23). Trigger to re-plan: connections over 60% of the maximum outside a deploy.

## Acceptance criteria
- [ ] Given `terraform validate`, tflint and checkov with `profile=prod`, then they pass, and the demo test `test_core_plan.py::test_demo_profile_unchanged` still passes.
- [ ] Given the prod plan JSON, then RDS has `multi_az=true`, `backup_retention_period=14`, `deletion_protection=true`, `skip_final_snapshot=false`, `publicly_accessible=false` and storage autoscaling (`tests/infra/test_core_prod_plan.py::test_rds_prod`).
- [ ] Given the prod plan JSON, then the replication group has 2 nodes, automatic failover, Multi-AZ, transit and at-rest encryption, an RBAC user group and `volatile-lru`, and `VALKEY_URL` is a SecureString (`test_core_prod_plan.py::test_valkey_prod`).
- [ ] Given `load_step` L1, L2 and L3, then the classes and storage match the table (`test_core_prod_plan.py::test_load_steps`).
- [ ] Given the prod plan JSON, then there are 3 subnet types in 2 zones, 2 NAT gateways, one S3 gateway endpoint, no interface endpoint, no task definition in `core`, and the security group sources of item 1 (`test_core_prod_plan.py::test_network`).
- [ ] Given a prod plan made with marker secret values, then no marker is in the plan JSON, every `aws_ssm_parameter` except the secret header uses `value_wo` (also `SMOKE_USER_PASSWORD`), there is no `random_password` other than the secret header, and `VALKEY_URL` is built with `rediss://` (`test_core_prod_plan.py::test_secrets_write_only`).
- [ ] Given the prod plan JSON, then each role has the grants of item 6 and no more for S3, `api` cannot write `erasure/replay-done/*`, `api` and `worker` have `xray:PutTraceSegments` and `ingest` and `kong` do not, the ops job role has `AdminCreateUser`, `AdminSetUserPassword`, `AdminGetUser` and `ListUsers` on the prod pool, and the schedule role allows only `ecs:RunTask` and `iam:PassRole` (`test_core_prod_plan.py::test_task_roles`).
- [ ] Given the prod `jobs` plan JSON, then task definitions `erase` and `erasure-replay` exist with `PERSIST_BUCKET`, secret `VALKEY_URL`, no `kong` container and the erasure role, both have `entryPoint` `["python","-m"]`, and the `command` of `erase` is `["src.erasure","run"]` (`tests/infra/test_jobs_prod_plan.py::test_erasure_tasks`).

The real apply checks run in E8-T14.
