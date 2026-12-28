---
key: "E7-T6"
title: "Terraform core: VPC, RDS PG17, buckets, Cognito, SSM, ECS cluster"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T3", "E4-T9"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "deep-dive/11-tech-stack.md#115-compute-network-iac-delivery", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals"]
issue: {"repo":"Keshav0375/FinAdvisor","number":367,"id":7043446364,"node_id":"I_kwDOSfd6OM8AAAABo9J2XA","url":"https://github.com/Keshav0375/FinAdvisor/issues/367"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the base of the per-env `core` stack: network, RDS PG17, buckets, Cognito pool, SSM parameters and ECS cluster of the env.

## Description
Why ([14.4](../../../arch/deep-dive/14-delivery-workflows.md#144-environments-and-iac)): `core` holds the VPC, RDS, the env S3 buckets (with the CloudFront log bucket), the Cognito pool (no app client), the SSM parameters, the ECS cluster, and Glue and Athena (`warehouse.tf`, E4-T9). It holds no task definition. E7-T7 adds the roles, security groups and log groups.

Build in `terraform/core/` (state key `envs/<env_id>/core.tfstate`, `default_tags` `project=finadvisor, env=<env_id>, stack=env`):

Variable `profile` (`demo` | `prod`, default `demo`; another value fails validation). This ticket builds `demo`. The `prod` values are E8-T12 and E8-T13. Until then a plan with `profile=prod` fails a precondition.

1. VPC: 2 public subnets (tasks with public IPs), 2 private subnets for RDS only, no NAT, S3 gateway endpoint.
2. RDS PostgreSQL 17.12 `db.t4g.micro`, single-AZ, private subnets, `backup_retention_period=0`, `skip_final_snapshot=true`, `delete_automated_backups=true`, `deletion_protection=false`, encrypted, not public, no Proxy, no log exports. Parameter group with `rds.force_ssl=1`. Whether the free plan accepts it is UNCONFIRMED; the fallback is `sslmode=require` in the client. pgvector floor 0.8.1. The master user name is `fa_admin` (ASSUMPTION), a `core` output; it has CREATEROLE and can create the `vector` extension. E7-T7 makes the `rds` security group and attaches it; until then nothing can reach the instance. The instance has the database `finadvisor` (`db_name`, ASSUMPTION), owned by `fa_admin`; its name is a `core` output and is the value of `DB_NAME`.
3. One env data bucket with the prefixes `bronze/`, `silver/`, `quarantine/`, `events/`, `gold/`, `athena-results/`: versioned, encrypted, Block Public Access, TLS-deny. Its name is the value of `BRONZE_BUCKET`. A separate CloudFront log bucket (objects expire after 30 days, ASSUMPTION; Block Public Access, TLS-deny). `PERSIST_BUCKET` is the bootstrap bucket (E7-T3), not made here.
4. Cognito user pool: admin-created users, immutable `custom:tenant_id` and `custom:role`, no app client (E7-T12).
5. SSM SecureString parameters with the AWS-managed key, marked sensitive:
   - from `TF_VAR`s fed by GitHub environment secrets: `OPENAI_API_KEY`, `OPENAI_API_KEY_INGEST`, `OPENAI_API_KEY_EVAL` (one per OpenAI project; the names are an ASSUMPTION), `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `KONG_LLM_API_KEY_NEXT` only when it is set;
   - random in Terraform: one password per DB role, the RDS master password, and the smoke user password `SMOKE_USER_PASSWORD` (name ASSUMPTION);
   - `VALKEY_URL` = `redis://localhost` in the demo.
   Each rotatable parameter name ends in a version (`.../openai/v1`); the variables `secret_versions` (name to live versions) and `secret_current` (name to version) are also `core` outputs, so `v2` can be added beside `v1` ([08 8.4](../../../arch/deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23)). Each version has its own `TF_VAR` value, so a new version never overwrites an old one. `core` also outputs the ARN of `KONG_LLM_API_KEY_NEXT`, empty when the parameter does not exist. The secret header value belongs to E7-T10.
6. ECS cluster. The Glue database and the Athena workgroup are in `terraform/core/warehouse.tf` (E4-T9). Keep that file, do not define them again, and add only the providers, variables and outputs around it. Pass it the name of the data bucket (result location `athena-results/`).
7. Outputs (`core-outputs.json`): subnets, the data bucket name (`BRONZE_BUCKET`), the CloudFront log bucket name, the RDS master user name, the database name, the Athena workgroup name, `secret_versions`, `secret_current`, pool id, parameter ARNs (built from names, so they are known in the plan JSON), cluster, RDS address.

Out of scope: IAM roles, security groups and log groups (E7-T7) and ALBs, listeners, target groups, rules and the secret header (E7-T10), all also in `terraform/core/`; task definitions (`jobs` E7-T9, `app` E7-T11 and E7-T25); CloudFront and the app client (E7-T12); the database schema (`40-migrate-seed`); prod sizes and the ops jobs (E8). The first apply and destroy on AWS; live run: E9-T2.

## Tests
- Unit: none. Terraform only.
- Integration: none. No code here connects to Postgres, Valkey, Kong or S3; the stack only declares them.
- Plan / workflow: `tests/infra/test_core_plan.py`.

## Acceptance criteria
- [ ] Given `terraform -chdir=terraform/core validate`, `tflint` and `checkov -d terraform/core`, then each passes; each checkov skip has a reason in the PR.
- [ ] Given the plan JSON, then there is no `aws_nat_gateway`, no Secrets Manager secret, no customer-managed KMS key and no `aws_ecs_task_definition`, and every taggable resource has `project`, `env` and `stack` (`tests/infra/test_core_plan.py::test_no_paid_extras`, `::test_tags_everywhere`).
- [ ] Given the plan, then RDS is `db.t4g.micro`, `17.12`, `multi_az=false`, `backup_retention_period=0`, `publicly_accessible=false` (`test_core_plan.py::test_rds_shape`).
- [ ] Given the plan, then the CloudFront log bucket expires objects after 30 days (`tests/infra/test_core_plan.py::test_cloudfront_log_bucket`).
- [ ] Given the plan, then there are exactly two S3 buckets in `core` (the data bucket, with versioning and encryption, and the CloudFront log bucket), both with Block Public Access and TLS-deny (`tests/infra/test_core_plan.py::test_env_buckets`).
- [ ] Given the plan with a second OpenAI version listed in `secret_versions`, then both parameters exist, the outputs hold `secret_versions` and `secret_current`, and `VALKEY_URL` is a SecureString (`test_core_plan.py::test_secret_versions`).
- [ ] Given the plan with `profile` unset and with `profile=demo`, then the two are equal; `profile=qa` and `profile=prod` fail (`test_core_plan.py::test_demo_profile_unchanged`).
- [ ] Given the plan, then RDS has `skip_final_snapshot=true`, `delete_automated_backups=true` and `deletion_protection=false`, so a destroy leaves no database or backup (`tests/infra/test_core_plan.py::test_destroy_leaves_no_rds`).
- [ ] Given the plan, then the RDS parameter group sets `rds.force_ssl=1` and the instance uses it (`tests/infra/test_core_plan.py::test_rds_force_ssl`).
