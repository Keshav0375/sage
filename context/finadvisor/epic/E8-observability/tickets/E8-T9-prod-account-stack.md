---
key: "E8-T9"
title: "Create the prod AWS account stack, roles and image repos"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T3"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/15-images-and-rollback.md#153-promotion-and-signing", "deep-dive/15-images-and-rollback.md#154-retention-and-weekly-check", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#164-manual-steps", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-077-everything-as-code", "decision-logs.md#adr-073-images-are-built-once-promoted-by-digest-and-signed"]
issue: {"repo":"Keshav0375/FinAdvisor","number":494,"id":7315809402,"node_id":"I_kwDOSfd6OM8AAAABtA5keg","url":"https://github.com/Keshav0375/FinAdvisor/issues/494"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Keshav has a separate paid AWS account with Terraform state, deploy roles and image repos.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): "a separate AWS account on the Paid plan (a Free plan account closes and loses its data). `env-down`, `sweep` and the reapers refuse to run when the account id is the prod account." ADR-059: "a separate AWS account without destroy tools".

Manual steps (Keshav, 16.4): open the account on the Paid plan, set MFA on root, apply the stack from his machine with the plan in the PR, and confirm the SNS email. Write the steps in `terraform/README.md`.

Build:
1. Variable `profile` (`demo` | `prod`, default `demo`) on `terraform/bootstrap/` (E7-T3), with its own prod backend (state in the prod account). Demo values change only as in item 5.
2. `profile=prod` creates: the S3 bucket (state, persist caches, ledger, `erasure/tombstones/`, release manifests; versioned, encrypted, Block Public Access, `prevent_destroy`), the GitHub OIDC provider, the roles `plan-ro` and `prod-deploy`, one AWS Budget (amount is a variable; default 2,500 USD is an ASSUMPTION from the L1 estimate) and the SNS alarm topic. The SNS topic policy keeps the owner-account statement and allows `events.amazonaws.com` `sns:Publish` (E8-T13). It creates no `env-admin` or `eval-rw` role, no Lambda reaper and no schedule.
3. Images and account setup in prod: ECR repos `fa-api` and `fa-kong` with immutable tags and basic scan on push; lifecycle "keep the last 30 `prod-*` images", "untagged images expire after 14 days"; ECR managed signing for both repos; a Resource Explorer index; the cost allocation tag `env`; X-Ray Transaction Search.
4. Roles (8.3). `prod-deploy` trusts only the repository's GitHub environment `prod`. It may: apply `dns-prod`, `core`, `edge`, `jobs`, `app`; run the prod jobs; `iam:PassRole` for the named roles; read demo ECR; push, sign and verify in prod ECR; write state, manifest and SPA objects; invalidate CloudFront; read the smoke user password in SSM. E8-T22 adds the restore grants to this role, also the allow to delete `fa-drill-*` instances. `plan-ro` is read only plus state read, plus `ecr:StartImageScan` for `weekly-digest` (ASSUMPTION). `plan-ro` trusts the default branch, so the scheduled plan needs no approval (ASSUMPTION).
   `prod-deploy` has an explicit IAM Deny for: `rds:DeleteDBInstance` and `rds:DeleteDBInstanceAutomatedBackup` (except instances named `fa-drill-*`, used by E8-T22), `rds:DeleteDBSnapshot`, `elasticache:DeleteReplicationGroup`, `s3:DeleteBucket`, `s3:DeleteObjectVersion` on the bootstrap bucket (ASSUMPTION on the action list).
5. Demo account: an ECR repository policy on the demo `fa-api` and `fa-kong` repos that lets the prod `prod-deploy` role read them (ASSUMPTION, 15.3).

Failure: a wrong or missing OIDC trust fails the workflow at login; nothing is created.

Out of scope: RDS and Valkey (E8-T12), the app (E8-T15), image copy and signature check (E8-T17), the deploy workflow (E8-T18), AWS Organizations and SCPs, the account id guard and the drift check (E8-T10).

## Acceptance criteria
- [ ] Given `terraform validate`, tflint and checkov with `profile=prod`, then they pass (commands in the PR).
- [ ] Given the prod plan JSON, then there is a versioned, encrypted bucket, roles `plan-ro` and `prod-deploy` only, exactly one AWS Budget and one SNS topic, and no Lambda, schedule, `env-admin` or `eval-rw`; the SNS topic policy has the owner-account statement and one that allows `events.amazonaws.com` `sns:Publish`; with `profile=demo` the only difference from before this ticket is the repository policy of item 5 (`tests/infra/test_bootstrap_prod_plan.py::test_prod_shape`, `::test_demo_only_repo_policy`).
- [ ] Given the prod plan JSON, then both ECR repos are immutable with scan on push and the two lifecycle rules, and signing, the Resource Explorer index, the cost tag and Transaction Search exist (`test_bootstrap_prod_plan.py::test_images_and_account_setup`); a lifecycle preview on the real repos runs (`aws ecr start-lifecycle-policy-preview`, output in the PR).
- [ ] Given the prod plan JSON, then `prod-deploy` has a Deny for each action of item 4 and its trust names only the GitHub environment `prod`; `plan-ro` has no write action except `ecr:StartImageScan` and trusts the default branch (`test_bootstrap_prod_plan.py::test_destroy_denied`, `::test_oidc_trust`).
- [ ] Given the demo plan JSON, then the repo policy allows only image read actions to the prod `prod-deploy` role (`test_bootstrap_prod_plan.py::test_demo_repo_policy`).
- [ ] Given the real account, then `aws freetier get-account-plan-state` shows a paid plan (output in the PR).
