---
key: "E7-T4"
title: "Add terraform/github and the scheduled drift workflow"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T3"]
arch_refs: ["deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#164-manual-steps", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "decision-logs.md#adr-077-everything-as-code", "deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079", "decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules"]
issue: {"repo":"Keshav0375/FinAdvisor","number":486,"id":7315803361,"node_id":"I_kwDOSfd6OM8AAAABtA5M4Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/486"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
GitHub branch rules, merge settings and environments live in `terraform/github/`, and a scheduled `drift` workflow reports any difference between git and the applied `bootstrap` and `github` stacks.

## Description
Why ([ADR-077](../../../arch/decision-logs.md#adr-077-everything-as-code)): everything is code; no console or hand change except the manual steps. [16.2](../../../arch/deep-dive/16-everything-as-code.md#162-what-is-code): "GitHub rulesets, environments | `terraform/github/` | TF GitHub provider | validate, tflint | from a laptop, plan in the PR | plan (needs a read token) | revert, apply". [14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052) row 9: "`drift` (scheduled; E7-T4) ... `terraform plan` on `bootstrap`, `github` and the prod stacks ..., with the read-only role `plan-ro`, one per account (daily is an ASSUMPTION); a difference is reported".

Build:
1. `terraform/github/` (GitHub provider pinned; state in the bootstrap bucket, key `github/terraform.tfstate`, ASSUMPTION; `use_lockfile = true`):
   - rules for `master` and `main` of FinAdvisor ([14.3.1](../../../arch/deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079), [ADR-079](../../../arch/decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules)), with today's protection (E2-T3 section 3): pull request required (no direct push), no bypass, administrators too, no force push, no deletion. Required status checks are the gate jobs `backend-gate`, `frontend-gate`, `kong-gate`, `infra-gate`, `security-gate`, `compose-gate`, `eval-smoke-gate`, and `ticket-title` on `master` only. They equal the constant of `.github/scripts/branch_rules.py`. Read the present rules first with `gh api`; do not drop a check or another value (for example `strict`).
   - ruleset or classic (14.3.1 point 6): rulesets with empty `bypass_actors`. Rulesets on a private repository need a paid GitHub plan. Check the repository kind and write it in the PR. Fallback: classic branch protection with "do not allow bypassing". One variable selects the kind (ASSUMPTION). Remove the old branch protection only after a ruleset is active (ASSUMPTION).
   - repository settings: delete branch on merge and auto-merge are on.
   - `import` blocks take over repository settings and environments, and, only with the classic kind, the branch protection. With the ruleset kind the rulesets are new: they hold every check and value of the present protection, also the gates added by hand ([16.4](../../../arch/deep-dive/16-everything-as-code.md#164-manual-steps) step 15), and the classic protection is removed by `gh api` after the rulesets are active (`terraform/README.md`). ASSUMPTION: a classic protection has no import into a ruleset.
   - environments `demo` and `prod` (the name `demo` is an ASSUMPTION). `prod` has required reviewers from a variable and deploys from the default branch only.
   - no secret value. Secrets are put into the environments by hand ([16.4](../../../arch/deep-dive/16-everything-as-code.md#164-manual-steps) step 4).
2. `terraform/README.md`: create the GitHub token or App, apply from a laptop with the plan in the PR (16.4 step 3), renew the token when it expires. Import what already exists. State that the state bucket comes from `bootstrap`, and that the script of E2-T3 keeps the rules until the first apply.
3. `.github/workflows/drift.yml`: `schedule` (daily, ASSUMPTION) and `workflow_dispatch`; role `plan-ro`; a matrix over `bootstrap` and `github`; `terraform plan -detailed-exitcode -lock=false`; exit 2 (difference) or 1 (error) makes the job red and writes the plan to the job summary; no `apply` step. The GitHub read token is a repository secret (name `DRIFT_GITHUB_TOKEN`, ASSUMPTION). E8-T10 adds the prod stacks to the matrix.
4. Add `terraform/github` to the `iac` job of `ci-infra.yml` (made by E7-T3): fmt, validate, tflint. E7-T3 already runs `terraform test` there. E7-T5 later replaces the list with a glob.

Out of scope: the prod stacks in drift (E8-T10), the GitHub Project board (manual, 16.4 step 13), auto-fix of drift.

live run: E9-T2 (first apply), E9-T3 (drift).

## Tests
- Unit: none. The ticket has no application code.
- Integration: none. No Postgres, Valkey, Kong or S3 code.
- Plan / workflow: `terraform/github/tests/github.tftest.hcl`, `tests/infra/test_github_plan.py`, `tests/infra/test_drift_workflow.py`

## Acceptance criteria
- [ ] Given `terraform -chdir=terraform/github fmt -check`, `terraform -chdir=terraform/github validate` and `tflint --chdir=terraform/github`, then each exits 0.
- [ ] Given `terraform -chdir=terraform/github test` (mocked provider), then the run `prod_environment_needs_review` in `terraform/github/tests/github.tftest.hcl` passes: `prod` has at least one required reviewer, `demo` exists, and no `github_actions_secret` or `github_actions_environment_secret` resource is planned.
- [ ] Given the same test, then the run `default_branch_ruleset` passes: the rules target `master` and `main`, are `active`, require a pull request, have no bypass actor, block force push and deletion, and list every check of the old protection; with the classic fallback selected, the protection enforces administrators.
- [ ] Given the plan JSON of the mocked test run (`terraform test -verbose -json`, ASSUMPTION; no token), then the required checks of each branch equal the constant of `branch_rules.py`, `ticket-title` is on `master` only, delete branch on merge and auto-merge are true, and the existing repository settings and environments have `import` blocks (`tests/infra/test_github_plan.py::test_branch_rules_and_merge_settings`).
- [ ] Given the present rules of `master` and `main`, then the planned rules hold every gate of `branch_rules.py`; with the classic kind each branch has an `import` block (`tests/infra/test_github_plan.py::test_takes_over_branch_rules`).
- [ ] Given `drift.yml`, then it has `schedule` and `workflow_dispatch`, plans exactly `bootstrap` and `github` with `-detailed-exitcode`, assumes `plan-ro` only and has no `apply` (`tests/infra/test_drift_workflow.py::test_drift_shape`).
- [ ] Given a stubbed `terraform` whose plan exits 0, 2 (a change by hand) or 1, when the plan step of `drift.yml` runs, then 0 is green, and 2 and 1 are red with the plan in the job summary (`tests/infra/test_drift_workflow.py::test_drift_exit_codes`).
