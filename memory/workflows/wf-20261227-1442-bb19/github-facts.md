# GitHub facts for ADR-079 (read 2026-12-27; free/pro/team; D = https://docs.github.com/en)
Some quotes come from the docs source (github/docs main), with template variables resolved; URL is the live page.
## 1. Required checks and skips
TS = D/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks
- paths-skipped workflow: "Associated checks stay in a "Pending" state and block merging" / "Avoid requiring workflows that can be skipped." TS
- if-skipped job: "The job reports "Success"" TS
- failed `needs`: "The dependent job is skipped and may not block merging" / "Use `always()` with `needs` for required checks that depend on other jobs." TS. Docs say "may not"; they do not say it reports Success.
- "Successful check statuses are `success`, `skipped`, and `neutral`." TS
- "If a job fails or is skipped, all jobs that need it are skipped" D/actions/how-tos/write-workflows/choose-what-workflows-do/use-jobs
- "Possible values are `success`, `failure`, `cancelled`, or `skipped`." D/actions/reference/workflows-and-actions/contexts (needs.<job_id>.result)
- Inference: an `always()` job must itself test the results and fail; `always()` alone only makes it run.
## 2. Job names and check names
- "make sure that job names are unique across all workflows. Using the same job name in multiple workflows can cause ambiguous status check results and block pull requests from being merged." D/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches (a tip, not an enforced rule)
RT = D/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets
- "Reusable workflow: The name format is `<job name> / <reusable job name>`." RT/troubleshooting-rules (caller job / called job)
- "Required status checks do not take workflow, matrix, or event trigger types into account." RT/troubleshooting-rules
## 3. Branch rules
PB = D/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- Classic: "By default, the restrictions of a branch protection rule do not apply to people with admin permissions to the repository or custom roles with the "bypass branch protections" permission in a repository." / "You can enable this setting to apply the restrictions to admins..." PB
- Rulesets: "you can allow certain users to bypass the rules in the ruleset." / "This can be users with a certain role, such as repository administrator, or it can be specific teams or GitHub Apps." RT/about-rulesets
- PR rule: "You can require that all changes to the target branch be associated with a pull request." RT/available-rules-for-rulesets
- Checks: "Required status checks can be checks or statuses." RT/available-rules-for-rulesets
- Up to date: "The topic branch must be up to date with the base branch before merging." RT/available-rules-for-rulesets
- "If you select Require branches to be up to date before merging, you must define a check for the protection to take effect." RT/creating-rulesets-for-a-repository
- Plans: "Rulesets are available in public repositories with GitHub Free and GitHub Free for organizations, and in public and private repositories with GitHub Pro, GitHub Team, and GitHub Enterprise Cloud." RT/about-rulesets
## 4. Delete head branches, auto-merge
- Setting: D/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-the-automatic-deletion-of-branches ("Branch protection rules and repository rules can also prevent branches being automatically deleted.")
- Retarget: "GitHub checks for any open pull requests in the same repository that specify the deleted branch as their base branch. GitHub automatically updates any such pull requests, changing their base branch to the merged pull request's base branch." D/pull-requests/how-tos/merge-and-close-pull-requests/merging-a-pull-request (worded "If you delete a head branch after its pull request has been merged"; automatic deletion not named there)
- Auto-merge: "people with write permissions can configure individual pull requests in the repository to merge automatically when all merge requirements are met." D/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-auto-merge-for-pull-requests-in-your-repository. "If someone who does not have write permissions pushes changes ... auto-merge will be disabled" (same page)
## 5. Reusable workflows
RW = D/actions/reference/workflows-and-actions/reusing-workflow-configurations ; HT = D/actions/how-tos/reuse-automations/reuse-workflows
- "You can connect up to ten levels of workflows." RW
- "You can call a maximum of 50 unique reusable workflows from a single workflow file." (includes nested trees) RW
- workflow_dispatch: "The maximum number of top-level properties for `inputs` is 25" / "maximum payload for `inputs` is 65,535 characters." D/actions/reference/workflows-and-actions/events-that-trigger-workflows
- "`GITHUB_TOKEN` permissions can only be the same or more restrictive in nested workflows." RW
- "To use an environment secret in a reusable workflow, set `environment` on the job in the reusable workflow. The job that calls the reusable workflow can't use the `environment` keyword." HT
- "If the caller workflow doesn't pass an environment secret, the secret resolves to an empty string in the reusable workflow. The workflow run doesn't show an error." HT. The page also describes `secrets: inherit` with environment precedence: test the exact secret wiring before claiming either way.
- "Subdirectories of the `workflows` directory are not supported." HT
## 6. Concurrency
CC = D/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency
- Levels: "You can also specify `concurrency` at the workflow level." (also job level) CC
- "By default, any existing `pending` job or workflow in the same concurrency group will be canceled and the new queued job or workflow will take its place." CC
- Queue exists: "To allow more than one `pending` job or workflow run to wait in the same concurrency group, use the optional `queue` property." `queue: max` = "Up to 100 jobs or workflow runs can be `pending`"; "The combination of `queue: max` and `cancel-in-progress: true` is not allowed" CC
- FIFO caveat: "ordering is not guaranteed." CC
- Caller/called same group: "If you use `jobs.<job_id>.concurrency.cancel-in-progress: true`, don't use the same value for `jobs.<job_id>.concurrency.group` in the called and caller workflows as this will cause the workflow that's already running to be cancelled." RW. Without cancel-in-progress: UNCONFIRMED.
## 7. schedule and workflow_dispatch
E = D/actions/reference/workflows-and-actions/events-that-trigger-workflows
- schedule: "Scheduled workflows will only run on the default branch." E
- both: "This event will only trigger a workflow run if the workflow file exists on the default branch." E
- "dispatch always uses the default-branch file" is UNCONFIRMED (the quote only requires that the file exist there).
## 8. Terraform integrations/github (master docs, no version pinned)
TF = https://registry.terraform.io/providers/integrations/github/latest/docs/resources
- `delete_branch_on_merge`: "Automatically delete head branch after a pull request is merged. Defaults to 'false'." TF/repository
- `allow_auto_merge`: "Set to 'true' to allow auto-merging pull requests on the repository." TF/repository
- ruleset `enforcement`: "Possible values for Enforcement are `disabled`, `active`, `evaluate`." TF/repository_ruleset
- `bypass_actors` actor_type: "`RepositoryRole`, `Team`, `Integration`, `OrganizationAdmin`, `DeployKey`, `EnterpriseOwner`, `User`"; bypass_mode: "`always`, `pull_request`, `exempt`." TF/repository_ruleset
- `required_status_checks` `context`: "The status check context name that must be present on the commit."; `strict_required_status_checks_policy`: "Whether pull requests targeting a matching branch must be tested with the latest code." TF/repository_ruleset
- Plans for private-repo rulesets: see section 3.
