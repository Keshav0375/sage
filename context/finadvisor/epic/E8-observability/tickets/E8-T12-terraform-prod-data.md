---
key: "E8-T12"
title: "Terraform prod core: network, RDS Multi-AZ and Valkey"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T6", "E7-T10", "E8-T9"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/07-scaling-failure-modes-and-recovery.md#prod-topology", "deep-dive/07-scaling-failure-modes-and-recovery.md#database-size-and-connections", "deep-dive/07-scaling-failure-modes-and-recovery.md#backup-restore-and-tombstone-replay", "deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay"]
issue: {"repo":"Keshav0375/FinAdvisor","number":497,"id":7315811745,"node_id":"I_kwDOSfd6OM8AAAABtA5toQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/497"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The `core` stack with `profile=prod` creates the prod network, a Multi-AZ database with backups and a replicated Valkey.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): "RDS PostgreSQL Multi-AZ with backups (14.8.2); ElastiCache for Valkey, primary + replica". 14.8.2: "Prod backups: 14 days, deletion protection, final snapshot."

Build the `prod` values of `terraform/core/` (variable `profile` from E7-T6). New variable `load_step` (`L1` default, `L2`, `L3`):

| | L1 | L2 | L3 |
|---|---|---|---|
| RDS class | db.t4g.medium | db.m7g.large | db.m7g.xlarge |
| Storage GB (ESTIMATE) | 50 | 100 | 400 |
| Valkey node | cache.t4g.micro | cache.t4g.small | cache.t4g.medium |

Remove the precondition of E7-T6 on `profile=prod` and the `profile=prod` case of `test_demo_profile_unchanged`.

1. Network, 2 zones, 3 subnet types: public subnets for the public ALB and one NAT gateway per zone; private app subnets for services, jobs and the internal ALB; private data subnets for RDS and Valkey. S3 gateway endpoint, no interface endpoints. No task has a public IP. Security groups as the 8.3 table: public ALB 443 from the CloudFront prefix list only; api 8000 from the public ALB; internal ALB 443 from api, worker and jobs; Kong 8000 and 8100 from the internal ALB; RDS 5432 and Valkey 6379 from api, worker and jobs; worker and jobs take no inbound. The ALBs of E7-T10 go in the public and private app subnets (their HTTPS listeners are E8-T14).
2. RDS PostgreSQL 17.12: Multi-AZ, storage autoscaling on (maximum 2x the start size, ASSUMPTION), encrypted, not public, `rds.force_ssl=1`, `backup_retention_period=14`, `deletion_protection=true`, `skip_final_snapshot=false` with a final snapshot name, `delete_automated_backups=false`, Terraform `prevent_destroy`. No RDS Proxy (our session setting pins connections). The master password is a sensitive input passed as `password_wo` with `password_wo_version`, never `random_password`; E8-T13 writes it to SSM (`DB_ADMIN_PASSWORD`) and tests it. The master user name is `fa_admin`, a `core` output (E7-T6). The prod instance is its own resource block, made only with `profile=prod`, because `prevent_destroy` takes only literal values and `env-down` must still destroy the demo instance. The demo instance block is made only with `profile=demo`. A local value picks the instance of the profile; every reference uses it.
3. ElastiCache for Valkey: replication group, cluster mode off, 1 primary and 1 replica in 2 zones, automatic failover, TLS required, encryption at rest, one RBAC user, `maxmemory-policy volatile-lru`. Not serverless. The password of the RBAC user is a sensitive input passed as `passwords_wo`, as in item 2.
4. Cognito pool, the one env data bucket (`BRONZE_BUCKET`), the CloudFront log bucket, ECS cluster, Glue database, Athena workgroup and log groups as demo; log retention 30 days. `core` has no task definition.

Failure: Valkey down never fails a turn (04 4.13); a zone loss fails over to the standby (RTO target 1 to 2 min, not measured).

Out of scope: the secrets, roles, jobs and the `schema-check` schedule (E8-T13), the services (E8-T15), alias records, HTTPS listeners and the workflow that applies this (E8-T14), restore grants and the drill (E8-T22). Live run: E9-T7. Trigger to re-plan: connections over 60% of the maximum outside a deploy.

## Tests
- Unit: none. The change is Terraform.
- Integration: none. The stack creates Postgres, Valkey and S3 resources, but no runtime code changes.
- Plan / workflow: `tests/infra/test_core_prod_plan.py`, `tests/infra/test_core_plan.py`

## Acceptance criteria
- [ ] Given `terraform validate`, tflint and checkov with `profile=prod`, then they pass, and the demo test `test_core_plan.py::test_demo_profile_unchanged` still passes.
- [ ] Given the prod plan JSON, then there is exactly one `aws_db_instance`, and it has `multi_az=true`, `backup_retention_period=14`, `deletion_protection=true`, `skip_final_snapshot=false`, `publicly_accessible=false` and storage autoscaling (`tests/infra/test_core_prod_plan.py::test_rds_prod`).
- [ ] Given the prod plan JSON, then the replication group has 2 nodes, automatic failover, Multi-AZ, transit and at-rest encryption, an RBAC user group and `volatile-lru` (`test_core_prod_plan.py::test_valkey_prod`).
- [ ] Given `load_step` L1, L2 and L3, then the classes and storage match the table (`test_core_prod_plan.py::test_load_steps`).
- [ ] Given the prod plan JSON, then there are 3 subnet types in 2 zones, 2 NAT gateways, one S3 gateway endpoint, no interface endpoint, no task definition in `core`, and the security group sources of item 1 (`test_core_prod_plan.py::test_network`).
- [ ] Given the prod plan JSON, then there is one Cognito user pool, the one env data bucket and the CloudFront log bucket, one ECS cluster, the Glue database and Athena workgroup, and log retention 30 days (`test_core_prod_plan.py::test_demo_parts_in_prod`).
