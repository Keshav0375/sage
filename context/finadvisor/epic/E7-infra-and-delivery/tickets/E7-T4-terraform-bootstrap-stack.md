---
key: "E7-T4"
title: "Terraform bootstrap stack: state, ECR, OIDC roles, budgets"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E0-T13"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#141-principles", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "decision-logs.md#adr-040-aws-target-platform-on-the-free-plan"]
issue: {"repo":"Keshav0375/FinAdvisor","number":366,"id":7043445407,"node_id":"I_kwDOSfd6OM8AAAABo9Jynw","url":"https://github.com/Keshav0375/FinAdvisor/issues/366"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Create the `bootstrap` Terraform stack that is applied once and kept: the state and persist bucket, ECR repos, the three GitHub OIDC roles, the SNS alarm topic and two Budgets.

## Description
Why (14.4): "Stacks: `bootstrap` (applied once by hand, kept), then per env `core`, `app`, `edge`. State: S3 in the bootstrap bucket, keys `envs/<env_id>/{core,app,edge}.tfstate`, `use_lockfile` (Terraform >= 1.11), no DynamoDB." Tags: bootstrap resources carry `project=finadvisor, stack=bootstrap`. And 8.3: "GitHub OIDC, three roles: plan-ro, env-admin, eval-rw; trust policy pins repo and branch/environment; no long-lived keys."

`terraform/` does not exist on master (the v2 GCP Terraform and `scripts/check_no_nat.sh` were deleted by E0-T16); create the directory from scratch for AWS. No network-policy guard script is recreated: the arch asks for none in this stack (the no-NAT check is a plan test in E7-T5).

Build `terraform/bootstrap/` (Terraform 1.17.x, AWS provider `~> 6.75`, us-east-1; first apply is local by Keshav, later runs are a `plan`-only drift check):
1. S3 bucket (versioned, SSE-S3, Block Public Access, policy denying non-TLS) with prefixes `envs/`, `registry/`, `evals/`, `ledger/`, `persist/` (bronze, embedding cache). ASSUMPTION: one bucket, as 14.4 lists it; output `persist_bucket` is this same bucket (the plan row says "persist bucket", the arch has one). Outputs go to `bootstrap-outputs.json`.
2. ECR repos `fa-api` and `fa-kong`, lifecycle keep last 5, image scan on push.
3. GitHub OIDC provider and three roles: `plan-ro` (read-only plus state read), `env-admin` (create and destroy resources tagged `env=<id>`, tag-conditioned where the service supports it, 8.3), `eval-rw` (write `evals/` and `ledger/` only). Trust policy pins `repo:<owner>/FinAdvisor` and branch `main` or the named GitHub environment.
4. SNS topic `fa-alarms` (email subscription variable) and two AWS Budgets (monthly cost; forecast), both notifying the topic.
5. `backend` config for the env stacks documented in `terraform/README.md` (`use_lockfile = true`).
6. CI: add an `iac` job to `.github/workflows/ci.yml` (setup Terraform 1.17.x and tflint, SHA-pinned actions, `permissions: contents: read`, no AWS credentials) that runs `terraform fmt -check -recursive`, `terraform init -backend=false && terraform validate` and `tflint` in `terraform/bootstrap`. Update `tests/ci/test_ci_workflow.py` to expect the job. E7-T10 widens it to all stacks and adds checkov. After merge the coordinator adds `iac` to the required checks of `master` (as for the E0-T16 job removals).
7. `tests/infra/` is new: `tests/infra/test_bootstrap_plan.py` runs over `terraform show -json` of a plan made with a mocked or no-credentials provider config (`skip_credentials_validation`), so it needs no AWS account.
The reaper Lambda is added by E7-T12, not here.

Out of scope: any per-env resource, the LLM-spend alarm (E8).

## Acceptance criteria
- [ ] Given `terraform -chdir=terraform/bootstrap fmt -check && validate`, then both exit 0; checkov reports no HIGH finding for the stack.
- [ ] Given a plan, then the bucket has versioning, encryption, Block Public Access and a TLS-deny statement (`tests/infra/test_bootstrap_plan.py::test_bucket_hardened`, over `terraform show -json`).
- [ ] Given the IAM plan, then no `aws_iam_access_key` or user exists and every role trust policy contains a `token.actions.githubusercontent.com:sub` condition naming the repo (`test_bootstrap_plan.py::test_oidc_trust_pinned`).
- [ ] Given the plan, then exactly 2 `aws_budgets_budget` and 1 SNS topic exist, and `ecr` lifecycle keeps 5 images (`test_bootstrap_plan.py::test_budgets_ecr`).
- [ ] Given a PR touching `terraform/bootstrap`, then the new CI job `iac` runs fmt, validate and tflint and passes; given a deliberately malformed `.tf` file it fails at `terraform fmt -check`; and `iac` is listed by `gh api repos/Keshav0375/FinAdvisor/branches/master/protection/required_status_checks --jq '.contexts[]'` after the coordinator step (run links in the PR).
- [ ] Given the applied stack, when the `bootstrap` workflow runs `plan` with the `plan-ro` role, then it reports 0 changes (job summary link in the PR).
