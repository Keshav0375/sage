---
key: "E7-T6"
title: "Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T3"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "deep-dive/11-tech-stack.md#115-compute-network-iac-delivery", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals", "decision-logs.md#adr-075-demo-runs-the-real-kong-path"]
issue: {"repo":"Keshav0375/FinAdvisor","number":367,"id":7043446364,"node_id":"I_kwDOSfd6OM8AAAABo9J2XA","url":"https://github.com/Keshav0375/FinAdvisor/issues/367"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the base of the per-env `core` stack: network, RDS PG17, buckets, Cognito pool, SSM parameters, ECS cluster and every IAM role, security group and log group of the env.

## Description
Why ([14.4](../../../arch/deep-dive/14-delivery-workflows.md#144-environments-and-iac)): `core` holds the VPC, RDS, the env S3 buckets (with the CloudFront log bucket), the Cognito pool (no app client), the SSM parameters, the ECS cluster, Glue and Athena (`warehouse.tf`, E4-T9), and "every task and execution role (a deploy role needs only `iam:PassRole`), security group and log group. No task definition".

Build in `terraform/core/` (state key `envs/<env_id>/core.tfstate`, `default_tags` `project=finadvisor, env=<env_id>, stack=env`):

Variable `profile` (`demo` | `prod`, default `demo`; another value fails validation). This ticket builds `demo`. The `prod` values are E8-T12. Until then a plan with `profile=prod` fails a precondition.

1. VPC: 2 public subnets (tasks with public IPs), 2 private subnets for RDS only, no NAT, S3 gateway endpoint.
2. Security groups ([08 8.3](../../../arch/deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)), also those of the two ALBs that E7-T11 creates:

   | Group | Inbound | Outbound |
   |---|---|---|
   | `public_alb` | 80 from the CloudFront prefix list | `api` 8000 |
   | `api` | 8000 from `public_alb` | `internal_alb` 80, RDS 5432, Valkey 6379, 443 |
   | `worker`, `jobs` | none | as `api`; 443 also covers OpenAI from the job sidecars |
   | `internal_alb` | 80 from `api`, `worker`, `jobs` | `kong` 8000 and 8100 |
   | `kong` | 8000 and 8100 from `internal_alb` | 443 |
   | `rds` | 5432 from `api`, `worker`, `jobs` | none |

   The shared demo task uses the `api` group (Valkey is on localhost). Demo fallback only (variable `edge_mode = alb_https`, from spike S-A1): `public_alb` accepts 443 from `demo_allowed_cidrs` (empty by default).
3. RDS PostgreSQL 17.12 `db.t4g.micro`, single-AZ, private subnets, `backup_retention_period=0`, `skip_final_snapshot=true`, `delete_automated_backups=true`, `deletion_protection=false`, encrypted, not public, no Proxy, no log exports. Parameter group with `rds.force_ssl=1`; if the free plan rejects it, use `sslmode=require` in the client and say so in the PR (UNCONFIRMED). pgvector floor 0.8.1.
4. Env S3 buckets for bronze, silver, quarantine and events, and the CloudFront log bucket (objects expire after 30 days, ASSUMPTION). All: Block Public Access, TLS-deny.
5. Cognito user pool: admin-created users, immutable `custom:tenant_id` and `custom:role`, no app client (E7-T12).
6. SSM SecureString parameters with the AWS-managed key, marked sensitive:
   - from `TF_VAR`s fed by GitHub environment secrets: `OPENAI_API_KEY`, `OPENAI_API_KEY_INGEST`, `OPENAI_API_KEY_EVAL` (one per OpenAI project; the names are an ASSUMPTION), `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `KONG_LLM_API_KEY_NEXT` only when it is set;
   - random in Terraform: one password per DB role, the RDS master password, and the smoke user password `SMOKE_USER_PASSWORD` (name ASSUMPTION);
   - `VALKEY_URL` = `redis://localhost` in the demo.
   Each rotatable parameter name ends in a version (`.../openai/v1`); a variable lists the live versions, so `v2` can be added beside `v1` ([08 8.4](../../../arch/deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23)). The secret header value belongs to E7-T11.
7. ECS cluster. The Glue database and the Athena workgroup are in `terraform/core/warehouse.tf` (E4-T9). Keep that file, do not define them again, and add only the providers, variables and outputs around it.
8. IAM roles, named `fa-<env_id>-<family>-task` and `-exec` (ASSUMPTION), one task role and one execution role for `kong` and for each job family: `migrate`, `seed`, ingest, `eval-probe`, `schema-check`, ledger export, ledger import, `smoke-ledger-check`, reindex drill, erasure drill, `index-flip`. The demo `api` and `worker` share one task role (the union) and one execution role.
   - execution role: ECR pull, log write to `/fa/<env_id>/*`, read of the SSM parameters named in that task definition's `secrets`;
   - `kong`: no AWS API grant;
   - api part: S3 read on `silver/`, `xray:PutTraceSegments`, no S3 write;
   - worker part and ingest: S3 read and write on `bronze/`, `silver/`, `quarantine/`, `events/`, write on `erasure/tombstones/`, Athena and Glue on the env workgroup, read and write on the persist caches; `xray:PutTraceSegments` for the worker part only;
   - erasure drill: the worker grants plus `s3:DeleteObjectVersion` on the env buckets;
   - `seed`: `cognito-idp:AdminCreateUser`, `AdminSetUserPassword` and `AdminGetUser` (a rerun reads the `sub`) on the env pool;
   - only `migrate` and `seed` may read the `fa_owner` password; `migrate` also reads the RDS master password, because the first migrate runs as the RDS admin ([05 5.4](../../../arch/deep-dive/05-data-model-and-storage.md#54-roles-d13), ASSUMPTION).
9. CloudWatch log groups `/fa/<env_id>/<family>` for every service and job family (also `index-flip`), with `retention_in_days=3` in the demo.
10. Outputs (`core-outputs.json`): subnets, security groups, role ARNs, log groups, bucket names, pool id, parameter ARNs (built from names, so they are known in the plan JSON), cluster, RDS address.

Out of scope: ALBs, listeners, target groups, rules and the secret header (E7-T11, also in `terraform/core/`); task definitions (`jobs` E7-T9, `app` E7-T11 and E7-T24); CloudFront and the app client (E7-T12); the database schema (`40-migrate-seed`); prod sizes and the ops jobs (E8).

## Acceptance criteria
- [ ] Given `terraform -chdir=terraform/core validate`, `tflint` and `checkov -d terraform/core`, then each passes; each checkov skip has a reason in the PR.
- [ ] Given the plan JSON, then there is no `aws_nat_gateway`, no Secrets Manager secret, no customer-managed KMS key and no `aws_ecs_task_definition`, and every taggable resource has `project`, `env` and `stack` (`tests/infra/test_core_plan.py::test_no_paid_extras`, `::test_tags_everywhere`).
- [ ] Given the plan, then RDS is `db.t4g.micro`, `17.12`, `multi_az=false`, `backup_retention_period=0`, `publicly_accessible=false` (`test_core_plan.py::test_rds_shape`).
- [ ] Given the plan, then the security group rules equal the table of item 2, no group allows `0.0.0.0/0` inbound, and with `edge_mode=cloudfront` there is no 443 rule on `public_alb` (`test_core_plan.py::test_security_groups`).
- [ ] Given the IAM plan, then `kong` task role has no policy, only `migrate` and `seed` execution roles can read the `fa_owner` parameter, only the erasure drill role has `s3:DeleteObjectVersion`, and no role of `api` can write S3 (`test_core_plan.py::test_iam_least_privilege`).
- [ ] Given the plan, then each family has a log group under `/fa/<env_id>/`, the CloudFront log bucket expires objects after 30 days, and the role names match `fa-<env_id>-<family>-(task|exec)` (`test_core_plan.py::test_names_and_logs`).
- [ ] Given the plan with a second OpenAI version listed, then both parameters exist and `VALKEY_URL` is a SecureString (`test_core_plan.py::test_secret_versions`).
- [ ] Given the plan with `profile` unset and with `profile=demo`, then the two are equal; `profile=qa` and `profile=prod` fail (`test_core_plan.py::test_demo_profile_unchanged`).
- [ ] Given a real apply in a scratch env, then `psql -c "CREATE EXTENSION vector; SELECT extversion FROM pg_extension WHERE extname='vector'"` returns 0.8.1 or higher (value in the PR).
- [ ] Given `terraform destroy` of the scratch env, then the tagging API returns no resource with that `env` (output pasted).
- [ ] Given the demo plan JSON, then every log group has `retention_in_days=3`, and `index-flip` has a task role, an execution role and a log group (`tests/infra/test_core_plan.py::test_log_retention_and_index_flip`).
