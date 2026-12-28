---
key: "E7-T7"
title: "Terraform core: IAM roles, security groups and log groups"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T6"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "decision-logs.md#adr-075-demo-runs-the-real-kong-path"]
issue: {"repo":"Keshav0375/FinAdvisor","number":487,"id":7315804314,"node_id":"I_kwDOSfd6OM8AAAABtA5Qmg","url":"https://github.com/Keshav0375/FinAdvisor/issues/487"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create every IAM role, security group and log group of the env in the `core` stack.

## Description
Why ([14.4](../../../arch/deep-dive/14-delivery-workflows.md#144-environments-and-iac)): `core` holds "every task and execution role (a deploy role needs only `iam:PassRole`), security group and log group. No task definition".

Build in `terraform/core/` (state key `envs/<env_id>/core.tfstate`, `default_tags` `project=finadvisor, env=<env_id>, stack=env`):

Declare the variables `edge_mode` (default `cloudfront`, result of E7-T1) and `demo_allowed_cidrs` (empty by default); E7-T10 uses them for the listener. The `rds` group is attached to the RDS instance of E7-T6.

1. Security groups ([08 8.3](../../../arch/deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)), also those of the two ALBs that E7-T10 creates:

   | Group | Inbound | Outbound |
   |---|---|---|
   | `public_alb` | 80 from the CloudFront prefix list | `api` 8000 |
   | `api` | 8000 from `public_alb` | `internal_alb` 80, RDS 5432, Valkey 6379, 443 |
   | `worker`, `jobs` | none | as `api`; 443 also covers OpenAI from the job sidecars |
   | `internal_alb` | 80 from `api`, `worker`, `jobs` | `kong` 8000 and 8100 |
   | `kong` | 8000 and 8100 from `internal_alb` | 443 |
   | `rds` | 5432 from `api`, `worker`, `jobs` | none |

   The shared demo task uses the `api` group (Valkey is on localhost). Demo fallback only (variable `edge_mode = alb_https`, from spike S-A1): `public_alb` accepts 443 from `demo_allowed_cidrs` (empty by default).
2. IAM roles, named `fa-<env_id>-<family>-task` and `-exec` (ASSUMPTION), one task role and one execution role for `kong` and for each job family: `migrate`, `seed`, ingest, `eval-probe`, `schema-check`, ledger import (one definition does export and import; there is no separate ledger export role), `smoke-ledger-check`, reindex drill, erasure drill, `index-flip`. The demo `api` and `worker` share one task role (the union) and one execution role, `fa-<env_id>-app-task` and `fa-<env_id>-app-exec` (ASSUMPTION).
   - execution role: ECR pull, log write to `/fa/<env_id>/*`, read of the SSM parameters named in that task definition's `secrets`, every live version of `secret_versions`; the `kong`, ingest and `eval-probe` execution roles also read `KONG_LLM_API_KEY_NEXT` when that parameter exists;
   - `kong`: no AWS API grant;
   - `silver/`, `bronze/`, `quarantine/`, `events/`, `gold/`, `athena-results/` are prefixes of the data bucket (`BRONZE_BUCKET`); `ledger/`, `embeddings/`, `erasure/tombstones/` and the caches are in the persist bucket;
   - every role that reads an object that may not exist also has `s3:ListBucket` on that bucket, else S3 answers access denied and not "no such key";
   - api part: S3 read on `silver/`, `xray:PutTraceSegments`, no S3 write;
   - worker part and ingest: S3 read and write on `bronze/`, `silver/`, `quarantine/`, `events/`, `gold/`, `athena-results/`, write on `erasure/tombstones/`, Athena and Glue on the env workgroup, read and write on the persist caches; `xray:PutTraceSegments` for the worker part only;
   - ledger import: get and put on `ledger/*` and `langfuse-units/*` of the persist bucket;
   - reindex drill: get and put on `embeddings/*` of the persist bucket;
   - `eval-probe`: no S3 grant (it embeds queries only, and query vectors are not cached);
   - erasure drill: the worker grants, plus `s3:DeleteObjectVersion` and `s3:ListBucketVersions` on the data bucket, plus `s3:DeleteObject`, `s3:DeleteObjectVersion` and `s3:ListBucketVersions` on the cache prefixes of the persist bucket (`embeddings/` and `bronze-cache/`);
   - `seed`: `cognito-idp:AdminCreateUser`, `AdminSetUserPassword` and `AdminGetUser` (a rerun reads the `sub`) on the env pool;
   - only `migrate` and `seed` may read the `fa_owner` password; `migrate` also reads the RDS master password (`DB_ADMIN_PASSWORD`), used only when the role `fa_owner` does not exist, because the first migrate runs as the RDS admin ([05 5.4](../../../arch/deep-dive/05-data-model-and-storage.md#54-roles-d13), ASSUMPTION).
3. CloudWatch log groups `/fa/<env_id>/<family>` for every service and job family (also `index-flip`), with `retention_in_days=3` in the demo.
4. Outputs (added to `core-outputs.json`): security groups, role ARNs, log groups.

Out of scope: ALBs, listeners, target groups, rules and the secret header (E7-T10, also in `terraform/core/`); task definitions (E7-T9, E7-T11, E7-T25); CloudFront and the app client (E7-T12); the database schema (`40-migrate-seed`); prod sizes and the ops jobs (E8). The first apply and destroy on AWS; live run: E9-T2.

## Tests
- Unit: none. Terraform only.
- Integration: none. IAM, security groups and log groups only; no code connects to Postgres, Valkey, Kong or S3.
- Plan / workflow: `tests/infra/test_core_plan.py`.

## Acceptance criteria
- [ ] Given the plan, then the security group rules equal the table of item 1, no group allows `0.0.0.0/0` inbound, and with `edge_mode=cloudfront` there is no 443 rule on `public_alb` (`test_core_plan.py::test_security_groups`).
- [ ] Given the IAM plan, then `kong` task role has no policy, only `migrate` and `seed` execution roles can read the `fa_owner` parameter, only the erasure drill role has `s3:DeleteObjectVersion`, only the `migrate` execution role can read the RDS master password, the ledger import role can get and put `ledger/*` and `langfuse-units/*`, and the shared role `fa-<env_id>-app-task` writes S3 only under the worker prefixes of item 2 (`test_core_plan.py::test_iam_least_privilege`).
- [ ] Given the plan, then each family has a log group under `/fa/<env_id>/`, and the role names match `fa-<env_id>-<family>-(task|exec)` (`test_core_plan.py::test_names_and_logs`).
- [ ] Given the plan, then every taggable role, security group and log group has the `env` tag, so the sweep finds it (`tests/infra/test_core_plan.py::test_tags_everywhere`).
- [ ] Given the demo plan JSON, then every log group has `retention_in_days=3`, and `index-flip` has a task role, an execution role and a log group (`tests/infra/test_core_plan.py::test_log_retention_and_index_flip`).
- [ ] Given `terraform -chdir=terraform/core validate`, then it exits 0.
