---
key: "E7-T4"
title: "Add terraform/github and the scheduled drift workflow"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T3"]
arch_refs: ["deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#164-manual-steps", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":486,"id":7315803361,"node_id":"I_kwDOSfd6OM8AAAABtA5M4Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/486"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
GitHub rulesets and environments live in `terraform/github/`, and a scheduled `drift` workflow reports any difference between git and the applied `bootstrap` and `github` stacks.

## Description
Why ([ADR-077](../../../arch/decision-logs.md#adr-077-everything-as-code)): everything is code; no console or hand change except the manual steps. [16.2](../../../arch/deep-dive/16-everything-as-code.md#162-what-is-code): "GitHub rulesets, environments | `terraform/github/` | TF GitHub provider | validate, tflint | from a laptop, plan in the PR | plan (needs a read token) | revert, apply". [14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052) row 9: "`drift` (scheduled; E7-T4) ... `terraform plan` on `bootstrap`, `github` and the prod stacks ..., with the read-only role `plan-ro`, one per account (daily is an ASSUMPTION); a difference is reported".

Build:
1. `terraform/github/` (GitHub provider pinned; state in the bootstrap bucket, key `github/terraform.tfstate`, ASSUMPTION; `use_lockfile = true`):
   - a ruleset for the default branch of FinAdvisor with today's protection: pull request required and the current required status checks. Read them first with `gh api`; do not drop one. Remove the old branch protection after the ruleset is active (ASSUMPTION).
   - environments `demo` and `prod` (the name `demo` is an ASSUMPTION). `prod` has required reviewers from a variable and deploys from the default branch only.
   - no secret value. Secrets are put into the environments by hand ([16.4](../../../arch/deep-dive/16-everything-as-code.md#164-manual-steps) step 4).
2. `terraform/README.md`: create the GitHub token or App, apply from a laptop with the plan in the PR (16.4 step 3), renew the token when it expires. Import what already exists.
3. `.github/workflows/drift.yml`: `schedule` (daily, ASSUMPTION) and `workflow_dispatch`; role `plan-ro`; a matrix over `bootstrap` and `github`; `terraform plan -detailed-exitcode -lock=false`; exit 2 (difference) or 1 (error) makes the job red and writes the plan to the job summary; no `apply` step. The GitHub read token is a repository secret (name `DRIFT_GITHUB_TOKEN`, ASSUMPTION). E8-T10 adds the prod stacks to the matrix.
4. Add `terraform/github` to the `iac` CI job (fmt, validate, tflint) if E7-T5 has not already made the job cover every stack.

Out of scope: the prod stacks in drift (E8-T10), the GitHub Project board (manual, 16.4 step 13), auto-fix of drift.

## Acceptance criteria
- [ ] Given `terraform -chdir=terraform/github fmt -check`, `terraform -chdir=terraform/github validate` and `tflint --chdir=terraform/github`, then each exits 0.
- [ ] Given `terraform -chdir=terraform/github test` (mocked provider), then the run `prod_environment_needs_review` in `terraform/github/tests/github.tftest.hcl` passes: `prod` has at least one required reviewer, `demo` exists, and no `github_actions_secret` or `github_actions_environment_secret` resource is planned.
- [ ] Given the same test, then the run `default_branch_ruleset` passes: the ruleset targets the default branch, is `active`, requires a pull request and lists every check of the old protection.
- [ ] Given `drift.yml`, then it has `schedule` and `workflow_dispatch`, plans exactly `bootstrap` and `github` with `-detailed-exitcode`, assumes `plan-ro` only and has no `apply` (`tests/infra/test_drift_workflow.py::test_drift_shape`).
- [ ] Given the applied stack, when `drift` runs, then both plans report 0 changes; after a hand change of a ruleset the next run is red, and after `terraform apply` it is green again (three run links in the PR).
- [ ] Given the first apply, then GitHub accepts the ruleset and the required reviewer on this repository's plan (ASSUMPTION): `terraform -chdir=terraform/github apply` exits 0 (output in the PR). If it refuses one, stop and report it in the PR.
