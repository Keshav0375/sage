---
key: "E7-T6"
title: "Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T3"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/03-system-context-and-boundaries.md#3-system-context-and-boundaries-v3-aws", "deep-dive/11-tech-stack.md#115-compute-network-iac-delivery", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/04-components-and-responsibilities.md#47-ecs-run-task-jobs-api-image-d18", "decision-logs.md#adr-040-aws-target-platform-on-the-free-plan", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals"]
issue: {"repo":"Keshav0375/FinAdvisor","number":367,"id":7043446364,"node_id":"I_kwDOSfd6OM8AAAABo9J2XA","url":"https://github.com/Keshav0375/FinAdvisor/issues/367"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the per-env `core` stack: network, single-AZ RDS PG17, env buckets, Cognito pool, SSM parameters, ECS cluster, task definitions for run-tasks, Glue and Athena.

## Description
Why (14.4): "`core`: VPC (2 public, 2 private for RDS only, no NAT, S3 gateway endpoint), RDS PG17 db.t4g.micro single-AZ `backup_retention_period=0`, env S3 buckets, Cognito pool (no app client), SSM SecureString parameters, ECS cluster, task definitions, task SG and log groups (so the `40`/`50` run-tasks can run before `app`), Glue database, Athena workgroup."

Build `terraform/core/` (state key `envs/<env_id>/core.tfstate`, tags `project=finadvisor, env=<env_id>, stack=env` on every resource via `default_tags`).

Variable `profile` (`demo` | `prod`, default `demo`, any other value fails validation). This ticket builds the `demo` values below; the `prod` values are E8-T11 and do not change the demo ones. Until E8-T11, a plan with `profile=prod` must fail validation or a precondition, so it can never create demo sizes under the prod name.
1. VPC: 2 public and 2 private subnets, no NAT, S3 gateway endpoint; SGs per 8.3: task SG inbound none here (the ALB rule is added in `app`), egress 443 plus 5432 to the RDS SG; RDS SG ingress from the task SG only.
2. RDS PostgreSQL 17.12 `db.t4g.micro`, single-AZ, private subnets, `backup_retention_period=0`, `skip_final_snapshot=true`, `delete_automated_backups=true`, `deletion_protection=false`, storage encrypted, no public access, no Proxy, no log exports. Parameter group enabling `rds.force_ssl=1`; if the free plan rejects it, document the `sslmode=require` client fallback in the PR (8.3 UNCONFIRMED). pgvector floor is >= 0.8.1 (confirm available version in us-east-1 at apply and record it).
3. Env S3 buckets (bronze, silver, quarantine, events, SPA is `edge`), Block Public Access, TLS-deny.
4. Cognito user pool (admin-created users, immutable `custom:tenant_id` and `custom:role`, no app client; the client is `edge`).
5. SSM SecureString parameters created from `TF_VAR`s fed by GitHub environment secrets, AWS-managed key: three OpenAI keys, one per OpenAI project: chat, ingest and eval (ADR-067; the parameter and GitHub secret names `OPENAI_API_KEY`, `OPENAI_API_KEY_INGEST`, `OPENAI_API_KEY_EVAL` are an ASSUMPTION), the Kong consumer key `KONG_LLM_API_KEY`, the Langfuse public and secret keys, the DB password per role and the CloudFront secret header. Also `VALKEY_URL`, one SecureString: `redis://localhost` in the demo (the Valkey container of E7-T9).
6. ECS cluster, CloudWatch log groups `/fa/<env_id>/*`, task execution role and task roles per 8.3, task definitions for the run-tasks, task SG, Glue database and Athena workgroup. Images are variables (`fa-api` and `fa-kong` in ECR at the git sha).
7. Run-task definitions (14.4, 06.6):
   - `ingest` and `eval-probe`: two containers. `kong` (`fa-kong` image, sidecar, `essential=false`, container health check `kong health`) and the job, named after the task (`essential=true`, `dependsOn` `kong` `HEALTHY`).
   - `migrate` and the drills: the job container only, no sidecar.
   - Every api-image job container also has `secrets` `KONG_LLM_API_KEY`: `migrate` and the drills load `Settings`, which requires it since E2-T4.
   - `kong` `secrets`: `OPENAI_API_KEY` (from the ingest project parameter in `ingest`, from the eval project parameter in `eval-probe`), `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`. Environment: `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`.
   - `ingest` and `eval-probe` job: `secrets` `KONG_LLM_API_KEY` (same SSM parameter as `kong`), the Langfuse keys and its DB password; environment `KONG_LLM_BASE_URL=http://localhost:8000/llm`. Never `OPENAI_API_KEY`.
   - If E2-T8 makes `VALKEY_URL` a required `Settings` field, every api-image job container also gets it as a secret (ASSUMPTION).
   - Every api-image task definition keeps `DB_POOL_SIZE=5` in the demo.
   - Build parameter ARNs from names, so `container_definitions` is known in the plan JSON.
Outputs are the interface for E7-T9 and the workflows (`core-outputs.json`).

Out of scope: the service, ALB, CloudFront, Cognito app client (E7-T9, E7-T10), application schema (E1 and E4 via `40-migrate-seed`).

From E1: open question: migration 0003 creates the roles, so on RDS the first migrate must run as an admin that has CREATEROLE and owns the database (the RDS master user), not as `fa_owner` (NOCREATEROLE); how does the migrate run-task get that login?

## Acceptance criteria
- [ ] Given `terraform validate`, tflint and checkov, then they pass; checkov skips are listed with a reason in the PR.
- [ ] Given the plan JSON, then no `aws_nat_gateway`, no Secrets Manager secret and no customer-managed KMS key exists, and every taggable resource has `project`, `env` and `stack` (`tests/infra/test_core_plan.py::test_no_paid_extras`, `::test_tags_everywhere`).
- [ ] Given the plan, then the RDS instance has class `db.t4g.micro`, engine version `17.12`, `multi_az=false`, `backup_retention_period=0`, `publicly_accessible=false` and its SG ingress source is the task SG only (`test_core_plan.py::test_rds_shape`).
- [ ] Given the plan JSON, then the `ingest` and `eval-probe` task definitions each have exactly two containers: `kong` with `essential=false` and a health check, and the job with `essential=true` and `dependsOn` `kong` `HEALTHY`; the `migrate` and drill definitions have no `kong` container (`tests/infra/test_core_plan.py::test_runtask_sidecar_shape`).
- [ ] Given the plan JSON, then `OPENAI_API_KEY` appears only in `kong` containers, each `kong` container has the four `secrets` of item 7 with `KONG_OFFLINE_ROUTE_ENABLED=false`, and each sidecar's job has `KONG_LLM_API_KEY` from the same parameter and `KONG_LLM_BASE_URL=http://localhost:8000/llm` (`test_core_plan.py::test_runtask_secret_split`).
- [ ] Given the plan JSON with `profile` unset and with `profile=demo`, then the two are equal, `DB_POOL_SIZE` is `5`, and `profile=qa` fails validation (`tests/infra/test_core_plan.py::test_demo_profile_unchanged`).
- [ ] Given the plan JSON, then the `ingest` `kong` container reads `OPENAI_API_KEY` from the ingest parameter, `eval-probe` from the eval parameter, and `VALKEY_URL` is a SecureString (`test_core_plan.py::test_openai_key_per_project`).
- [ ] Given a real apply in a scratch env, then `psql ... -c "CREATE EXTENSION vector; SELECT extversion FROM pg_extension WHERE extname='vector'"` returns a version >= 0.8.1 and the value is recorded in the PR.
- [ ] Given `terraform destroy` of the scratch env, then the tagging API returns no resource with that `env` (output pasted).
- [ ] Given the plan JSON, then the `migrate` and drill job containers have `secrets` `KONG_LLM_API_KEY` from the same parameter as `kong` and no `OPENAI_API_KEY` (`tests/infra/test_core_plan.py::test_jobs_boot_secrets`).
