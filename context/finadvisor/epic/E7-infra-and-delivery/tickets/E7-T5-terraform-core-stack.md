---
key: "E7-T5"
title: "Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T4"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/03-system-context-and-boundaries.md#3-system-context-and-boundaries-v3-aws", "deep-dive/11-tech-stack.md#115-compute-network-iac-delivery", "decision-logs.md#adr-040"]
issue: {"repo":"Keshav0375/FinAdvisor","number":367,"id":7043446364,"node_id":"I_kwDOSfd6OM8AAAABo9J2XA","url":"https://github.com/Keshav0375/FinAdvisor/issues/367"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Create the per-env `core` stack: network, single-AZ RDS PG17, env buckets, Cognito pool, SSM parameters, ECS cluster, task definitions for run-tasks, Glue and Athena.

## Description
Why (14.4): "`core`: VPC (2 public, 2 private for RDS only, no NAT, S3 gateway endpoint), RDS PG17 db.t4g.micro single-AZ `backup_retention_period=0`, env S3 buckets, Cognito pool (no app client), SSM SecureString parameters, ECS cluster, task definitions, task SG and log groups (so the `40`/`50` run-tasks can run before `app`), Glue database, Athena workgroup."

Build `terraform/core/` (state key `envs/<env_id>/core.tfstate`, tags `project=finadvisor, env=<env_id>, stack=env` on every resource via `default_tags`):
1. VPC: 2 public and 2 private subnets, no NAT, S3 gateway endpoint; SGs per 8.3: task SG inbound none here (the ALB rule is added in `app`), egress 443 plus 5432 to the RDS SG; RDS SG ingress from the task SG only.
2. RDS PostgreSQL 17.12 `db.t4g.micro`, single-AZ, private subnets, `backup_retention_period=0`, `skip_final_snapshot=true`, `delete_automated_backups=true`, `deletion_protection=false`, storage encrypted, no public access, no Proxy, no log exports. Parameter group enabling `rds.force_ssl=1`; if the free plan rejects it, document the `sslmode=require` client fallback in the PR (8.3 UNCONFIRMED). pgvector floor is >= 0.8.1 (confirm available version in us-east-1 at apply and record it).
3. Env S3 buckets (bronze, silver, quarantine, events, SPA is `edge`), Block Public Access, TLS-deny.
4. Cognito user pool (admin-created users, immutable `custom:tenant_id` and `custom:role`, no app client; the client is `edge`).
5. SSM SecureString parameters (Anthropic, Voyage, Langfuse keys, DB passwords per role, CloudFront secret header) created from `TF_VAR`s fed by GitHub environment secrets; AWS-managed key.
6. ECS cluster, CloudWatch log groups `/fa/<env_id>/*`, task execution role and task roles per 8.3, task definitions for the api-image run-tasks (migrate, ingest, drills), task SG, Glue database and Athena workgroup.
Outputs are the interface for E7-T6 and the workflows (`core-outputs.json`).

Out of scope: the service, ALB, CloudFront, Cognito app client (E7-T6, T7), application schema (E1 and E4 via `40-migrate-seed`).

From E1: open question: migration 0003 creates the roles, so on RDS the first migrate must run as an admin that has CREATEROLE and owns the database (the RDS master user), not as `fa_owner` (NOCREATEROLE); how does the migrate run-task get that login?

## Acceptance criteria
- [ ] Given `terraform validate`, tflint and checkov, then they pass; checkov skips are listed with a reason in the PR.
- [ ] Given the plan JSON, then no `aws_nat_gateway`, no Secrets Manager secret and no customer-managed KMS key exists, and every taggable resource has `project`, `env` and `stack` (`tests/infra/test_core_plan.py::test_no_paid_extras`, `::test_tags_everywhere`).
- [ ] Given the plan, then the RDS instance has class `db.t4g.micro`, engine version `17.12`, `multi_az=false`, `backup_retention_period=0`, `publicly_accessible=false` and its SG ingress source is the task SG only (`test_core_plan.py::test_rds_shape`).
- [ ] Given a real apply in a scratch env, then `psql ... -c "CREATE EXTENSION vector; SELECT extversion FROM pg_extension WHERE extname='vector'"` returns a version >= 0.8.1 and the value is recorded in the PR.
- [ ] Given `terraform destroy` of the scratch env, then the tagging API returns no resource with that `env` (output pasted).
