---
key: "E7-T17"
title: "Terraform prod data: RDS Multi-AZ with backups and ElastiCache Valkey"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T5", "E7-T16"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay"]
issue: null
branch: null
pr: null
updated: "2026-12-26"
---
## Summary
The `core` stack with `profile=prod` creates the prod network, a Multi-AZ database with backups and a replicated Valkey.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): "RDS PostgreSQL Multi-AZ with backups (14.8.2); ElastiCache for Valkey, primary + replica". 14.8.2: "Prod backups: 14 days, deletion protection, final snapshot."

Build the `prod` values of `terraform/core/` (variable `profile` from E7-T5). New variable `load_step` (`L1` default, `L2`, `L3`):

| | L1 | L2 | L3 |
|---|---|---|---|
| RDS class | db.t4g.medium | db.m7g.large | db.m7g.xlarge |
| Storage GB (ESTIMATE) | 50 | 100 | 400 |
| Valkey node | cache.t4g.micro | cache.t4g.small | cache.t4g.medium |

1. Network: 2 zones; public subnets for tasks; private subnets for RDS and Valkey; no NAT; S3 gateway endpoint. RDS and Valkey security groups allow the task security group only.
2. RDS PostgreSQL 17.12: Multi-AZ, storage autoscaling on (maximum 2x the start size, ASSUMPTION), encrypted, not public, `rds.force_ssl=1`, `backup_retention_period=14`, `deletion_protection=true`, `skip_final_snapshot=false` with a final snapshot name, `delete_automated_backups=false`, Terraform `prevent_destroy`. No RDS Proxy (our session setting pins connections).
3. ElastiCache for Valkey: replication group, cluster mode off, 1 primary and 1 replica in 2 zones, automatic failover, TLS required, encryption at rest, one RBAC user, `maxmemory-policy volatile-lru`. Not serverless.
4. SSM SecureString `VALKEY_URL` = `rediss://<user>:<password>@<primary endpoint>:6379`. The other secrets as E7-T5, from the GitHub environment `prod`, with prod OpenAI project keys.
5. Cognito pool, buckets, ECS cluster and the `migrate` and `ingest` task definitions as demo; log retention 30 days; no `eval-probe` or `*-drill` definitions (ASSUMPTION).
6. Run-task definitions `erase` (`python -m erasure run`, E4-T10) and `erasure-replay` (`python -m erasure replay`, E4-T12; names are ASSUMPTION): api image, job container only, DB login `fa_worker`, the DB settings of `migrate`, `PERSIST_BUCKET` = the E7-T16 bucket, secrets `KONG_LLM_API_KEY` and `VALKEY_URL` (E7-T21 also runs a one-off worker from `erasure-replay`).
7. One task role for both: the worker grants (8.3), S3 `DeleteObjectVersion` on the env buckets, and in the persist bucket read, write and list on `erasure/tombstones/` and `erasure/replay-done/` (the replay reads the tombstones and writes the marker).

Failure: Valkey down never fails a turn (04 4.13); a zone loss fails over to the standby (RTO target 1 to 2 min, not measured).

Out of scope: the service (E7-T18), the edge (E7-T19), the restore drill (E7-T21). Trigger to re-plan: connections over 60% of the maximum outside a deploy.

## Acceptance criteria
- [ ] Given `terraform validate`, tflint and checkov with `profile=prod`, then they pass, and the demo test `test_core_plan.py::test_demo_profile_unchanged` still passes.
- [ ] Given the prod plan JSON, then RDS has `multi_az=true`, `backup_retention_period=14`, `deletion_protection=true`, `skip_final_snapshot=false`, `publicly_accessible=false` and storage autoscaling (`tests/infra/test_core_prod_plan.py::test_rds_prod`).
- [ ] Given the prod plan JSON, then the replication group has 2 nodes, automatic failover, Multi-AZ, transit and at-rest encryption, an RBAC user group and `volatile-lru`, and `VALKEY_URL` is a SecureString that starts with `rediss://` (`test_core_prod_plan.py::test_valkey_prod`).
- [ ] Given `load_step` L1, L2 and L3, then the classes and storage match the table (`test_core_prod_plan.py::test_load_steps`).
- [ ] Given the prod plan JSON, then there is no NAT gateway, and RDS and Valkey ingress comes from the task security group only (`test_core_prod_plan.py::test_private_data`).
- [ ] Given the prod plan JSON, then task definitions `erase` and `erasure-replay` exist with `PERSIST_BUCKET` and secret `VALKEY_URL`, and their task role allows read and write on `erasure/tombstones/*` and `erasure/replay-done/*` (`test_core_prod_plan.py::test_erasure_tasks`).
- [ ] Given the real apply, then `aws rds describe-db-instances` shows `MultiAZ: true` and `aws elasticache describe-replication-groups` shows automatic failover `enabled` (outputs in the PR).
