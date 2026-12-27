---
key: "E7-T3"
title: "Terraform bootstrap stack: state, ECR, OIDC roles, budgets"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E0-T13"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/15-images-and-rollback.md#154-retention-and-weekly-check", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#164-manual-steps", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/09-observability.md#91-tracing", "decision-logs.md#adr-073-images-are-built-once-promoted-by-digest-and-signed", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":366,"id":7043445407,"node_id":"I_kwDOSfd6OM8AAAABo9Jynw","url":"https://github.com/Keshav0375/FinAdvisor/issues/366"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the `bootstrap` Terraform stack that is applied from a laptop and kept: the state bucket, ECR repos, the three GitHub OIDC roles, the alarm topic, two Budgets and the account settings.

## Description
Why ([14.4](../../../arch/deep-dive/14-delivery-workflows.md#144-environments-and-iac)): "`bootstrap` (from a laptop, kept), then per env `core`, `edge`, `jobs`, `app`". [16.4](../../../arch/deep-dive/16-everything-as-code.md#164-manual-steps) step 2: the first apply and each later change run from a laptop, with the plan in the PR, because this stack creates the state bucket and the OIDC roles that CI needs.

E4-T9 creates only `terraform/core/warehouse.tf`; nothing else is under `terraform/`. Keep that file and create the rest.

Build `terraform/bootstrap/` (Terraform 1.17.x, AWS provider `~> 6.75`, us-east-1, tags `project=finadvisor, stack=bootstrap`):
1. One S3 bucket (versioned, SSE-S3, Block Public Access, policy that denies non-TLS) with prefixes `envs/`, `registry/`, `releases/`, `evals/`, `ledger/`. The same bucket holds the caches and tombstones of `PERSIST_BUCKET`: `embeddings/` (E2-T6), `bronze-cache/` and `erasure/tombstones/`. Output `persist_bucket` is this bucket. After the first apply, move the state of this stack into the bucket (key `bootstrap/terraform.tfstate`, ASSUMPTION), so the drift job can read it. Outputs go to `bootstrap-outputs.json`.
2. ECR repos `fa-api` and `fa-kong`: immutable tags, basic scan on push, lifecycle "keep 30" and "untagged images expire after 14 days" ([15.4](../../../arch/deep-dive/15-images-and-rollback.md#154-retention-and-weekly-check)).
3. GitHub OIDC provider and three roles ([08 8.3](../../../arch/deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)). Each trust policy pins the repo and a branch or GitHub environment. No access key, no IAM user.
   - `plan-ro`: read only, plus state read; `ecr:StartImageScan` for `weekly-digest` (ASSUMPTION).
   - `env-admin`: create and destroy resources tagged `env=<id>` (tag condition where the service supports it); write state, the manifest and the ledger in the bucket; `s3:ListBucket` on the bootstrap bucket, so that a missing object reads as missing and not as access denied; push to ECR.
   - `eval-rw`: `ecs:RunTask` and `ecs:DescribeTasks` for the `eval-probe` and ledger-import definitions of an env; `iam:PassRole` for their roles; read their logs, `envs/*/env-report.json` (it holds the env outputs) and the smoke user, and never a `*.tfstate` object; write `evals/` and the ledger export; for `report.yml` (E7-T19), read `envs/*/env-report.json` and `evals/*` and write `envs/*/report/*`; `cognito-idp:AdminInitiateAuth` on user pools tagged with an env, and `ssm:GetParameter` on the smoke user password parameter of an env (the eval run logs in, E7-T19). Family and role names follow `fa-<env_id>-<family>` (ASSUMPTION; E7-T7 and E7-T9 use the same names).
4. SNS topic `fa-alarms` (email subscription from a variable) and two AWS Budgets (monthly cost; forecast) that notify it.
5. Account settings: a Resource Explorer index, the cost allocation tag `env` (if AWS does not know the key yet, activate it with a second apply after the first env) and X-Ray Transaction Search ([09 9.1](../../../arch/deep-dive/09-observability.md#91-tracing)).
6. `.github/workflows/bootstrap.yml` (dispatch, role `plan-ro`): `plan -lock=false` only (`plan-ro` cannot write the lock file), never `apply` ([14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052) row 0).
7. `terraform/README.md`: the laptop apply steps and the backend config of the env stacks (`use_lockfile = true`, keys `envs/<env_id>/{core,edge,jobs,app}.tfstate`).
8. CI: add an `iac` job to `.github/workflows/ci.yml` (Terraform 1.17.x and tflint, SHA-pinned actions, `permissions: contents: read`, no AWS credentials): `terraform fmt -check -recursive`, `terraform init -backend=false && terraform validate`, `tflint` in `terraform/bootstrap`. The `iac` job also installs pytest itself and runs `python -m pytest tests/infra` (E7-T18 adds `tests/smoke`; a later ticket whose tests import another package, for example `moto`, adds it to this install), and runs `terraform init -backend=false && terraform test` in each `terraform/*/` directory that has `*.tftest.hcl` files. Update `tests/ci/test_ci_workflow.py`. After merge the coordinator adds `iac` to the required checks of the default branch.
9. `tests/infra/test_bootstrap_plan.py` (new) runs over `terraform show -json` of a plan made without real credentials (`skip_credentials_validation`), so it needs no AWS account.

Out of scope: per-env resources, the reaper Lambda (E7-T20), the prod account and ECR signing (E8-T9), alarms (E8).

## Acceptance criteria
- [ ] Given `terraform -chdir=terraform/bootstrap fmt -check` and `terraform -chdir=terraform/bootstrap validate`, then both exit 0, and `checkov -d terraform/bootstrap` reports no HIGH finding.
- [ ] Given a plan, then the bucket has versioning, encryption, Block Public Access and a TLS-deny statement (`tests/infra/test_bootstrap_plan.py::test_bucket_hardened`).
- [ ] Given the IAM plan, then there is no `aws_iam_access_key` or IAM user, there are exactly the roles `plan-ro`, `env-admin`, `eval-rw`, every trust policy has a `token.actions.githubusercontent.com:sub` condition that names the repo, `plan-ro` has no write action except `ecr:StartImageScan`, and `eval-rw` has `ecs:RunTask` only for the two families, read under `envs/` only on `envs/*/env-report.json`, read on `evals/*`, write on `envs/*/report/*`, `cognito-idp:AdminInitiateAuth` only on env-tagged pools and `ssm:GetParameter` only on the smoke user password parameter; `env-admin` can list the bootstrap bucket (`test_bootstrap_plan.py::test_oidc_roles`).
- [ ] Given the IAM plan, then no `s3:GetObject` statement of `eval-rw` matches `envs/x/core.tfstate`, `envs/x/jobs.tfstate`, `bootstrap/terraform.tfstate` or `github/terraform.tfstate`, and one matches `envs/x/env-report.json` (`tests/infra/test_bootstrap_plan.py::test_eval_rw_reads_no_state`).
- [ ] Given the plan, then `fa-api` and `fa-kong` have immutable tags, scan on push, and a lifecycle of 30 images with untagged expiry at 14 days (`test_bootstrap_plan.py::test_ecr_retention`).
- [ ] Given the plan, then there are exactly 2 `aws_budgets_budget`, 1 SNS topic, a Resource Explorer index and the cost allocation tag `env` (`test_bootstrap_plan.py::test_account_setup`).
- [ ] Given the applied stack, then `aws xray get-trace-segment-destination` returns `Destination: CloudWatchLogs` with `Status: ACTIVE` (output pasted in the PR).
- [ ] Given a PR that touches `terraform/bootstrap`, then the CI job `iac` passes; given a malformed `.tf` file it fails at `terraform fmt -check`; after the coordinator step `gh api repos/Keshav0375/FinAdvisor/branches/master/protection/required_status_checks --jq '.contexts[]'` lists `iac` (links in the PR).
- [ ] Given the applied stack with state in the bucket, when the `bootstrap` workflow runs with `plan-ro`, then the plan reports 0 changes (job summary link in the PR).
- [ ] Given a failing test in `tests/infra/`, then the `iac` job fails (`tests/ci/test_ci_workflow.py::test_iac_runs_infra_tests`).
