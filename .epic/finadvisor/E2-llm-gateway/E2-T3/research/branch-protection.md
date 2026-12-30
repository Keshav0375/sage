# E2-T3 Facts for `.github/scripts/branch_rules.py`

## Answer

- `master` has classic protection: 8 required checks, `strict: false`, `enforce_admins: false`, no PR requirement. `main` is unprotected (GET gives HTTP 404 "Branch not protected"). There are no rulesets. The repo is public.
- The script, per branch: GET (the 404 "Branch not protected" means empty; any other error aborts), build the full body, then `gh api --method PUT repos/Keshav0375/FinAdvisor/branches/<b>/protection --input -`.
- Use classic PUT as the ticket says, with `enforce_admins: true`. Rulesets come with E7-T4.

## Evidence

### (a) Live state, read 2026-12-30 (GET only; raw file `research/gh-get.md`)

`gh api repos/Keshav0375/FinAdvisor/branches/master/protection` (exit 0):

```json
{"url":"https://api.github.com/repos/Keshav0375/FinAdvisor/branches/master/protection","required_status_checks":{"url":"https://api.github.com/repos/Keshav0375/FinAdvisor/branches/master/protection/required_status_checks","strict":false,"contexts":["compose","ticket-title","backend-static","backend-unit","backend-integration","pip-audit","gitleaks","trivy"],"contexts_url":"https://api.github.com/repos/Keshav0375/FinAdvisor/branches/master/protection/required_status_checks/contexts","checks":[{"context":"compose","app_id":15368},{"context":"ticket-title","app_id":null},{"context":"backend-static","app_id":15368},{"context":"backend-unit","app_id":15368},{"context":"backend-integration","app_id":15368},{"context":"pip-audit","app_id":15368},{"context":"gitleaks","app_id":15368},{"context":"trivy","app_id":15368}]},"required_signatures":{"url":"https://api.github.com/repos/Keshav0375/FinAdvisor/branches/master/protection/required_signatures","enabled":false},"enforce_admins":{"url":"https://api.github.com/repos/Keshav0375/FinAdvisor/branches/master/protection/enforce_admins","enabled":false},"required_linear_history":{"enabled":false},"allow_force_pushes":{"enabled":false},"allow_deletions":{"enabled":false},"block_creations":{"enabled":false},"required_conversation_resolution":{"enabled":false},"lock_branch":{"enabled":false},"allow_fork_syncing":{"enabled":false}}
```

`.../branches/main/protection` (exit 1, stderr `gh: Branch not protected (HTTP 404)`):

```json
{"message":"Branch not protected","documentation_url":"https://docs.github.com/rest/branches/branch-protection#get-branch-protection","status":"404"}
```

`.../rulesets`: `[]`. Repo: `{"allow_auto_merge":true,"default_branch":"main","delete_branch_on_merge":true,"private":false}`.

App 15368 is GitHub Actions: https://api.github.com/apps/github-actions returns `id 15368, slug github-actions` (read 2026-12-30).

### (b) PUT body fields

Sources: https://docs.github.com/en/rest/branches/branch-protection#update-branch-protection (header `X-GitHub-Api-Version: 2026-03-10`, read 2026-12-30), and the OpenAPI description 1.1.4 (`github/rest-api-description`, `api.github.com.json`, main; full schema in `research/openapi-and-jobs.md`). "Req" = in the schema's `required`.

| Field | Type | Req | Null | Source sentence |
|---|---|---|---|---|
| `required_status_checks` | object | yes | yes | "Require status checks to pass before merging. Set to `null` to disable." |
| `.strict` | boolean | yes (inside object) | no | "Require branches to be up to date before merging." |
| `.contexts` | string[] | yes (inside object) | no | "Closing down notice: The list of status checks to require in order to merge into this branch. If any of these checks have recently been set by a particular GitHub App, they will be required to come from that app in future for the branch to merge. Use `checks` instead of `contexts` for more fine-grained control." Schema: `deprecated: true`. No removal date is given. |
| `.checks[]` | object[] | no | no | "The list of status checks to require in order to merge into this branch." |
| `.checks[].context` | string | yes | no | "The name of the required check" |
| `.checks[].app_id` | integer | no | no | "Omit this field to automatically select the GitHub App that has recently provided this check, or any app if it was not set by a GitHub App. Pass -1 to explicitly allow any app to set the status." |
| `enforce_admins` | boolean | yes | yes | "Set to `true` to enforce required status checks for repository administrators. Set to `null` to disable." |
| `required_pull_request_reviews` | object | yes | yes | "Require at least one approving review on a pull request, before merging. Set to `null` to disable." |
| `.required_approving_review_count` | integer | no | no | "Use a number between 1 and 6 or 0 to not require reviewers." |
| `.dismiss_stale_reviews` | boolean | no | no | "Set to `true` if you want to automatically dismiss approving reviews when someone pushes a new commit." |
| `.require_code_owner_reviews` | boolean | no | no | "Blocks merging pull requests until code owners review them." |
| `.require_last_push_approval` | boolean | no | no | "Whether the most recent push must be approved by someone other than the person who pushed it. Default: `false`." |
| `.dismissal_restrictions` | object (`users`,`teams`,`apps` string[]) | no | no | "Omit this parameter for personal repositories." |
| `.bypass_pull_request_allowances` | object (same three arrays) | no | no | "Allow specific users, teams, or apps to bypass pull request requirements." |
| `restrictions` | object (`users`, `teams` required; `apps`) | yes | yes | "User, app, and team `restrictions` are only available for organization-owned repositories. Set to `null` to disable." |
| `required_linear_history` | boolean | no | no | "Enforces a linear commit Git history... Default: `false`." |
| `allow_force_pushes` | boolean | no | yes | "Set to `true` to allow force pushes. Set to `false` or `null` to block force pushes. Default: `false`." |
| `allow_deletions` | boolean | no | no | "Set to `false` to prevent deletion of the protected branch. Default: `false`." |
| `block_creations` | boolean | no | no | "Set to `true` to restrict new branch creation. Default: `false`." |
| `required_conversation_resolution` | boolean | no | no | "Set to `false` to disable. Default: `false`." |
| `lock_branch` | boolean | no | no | "Whether to set the branch as read-only... Default: `false`." |
| `allow_fork_syncing` | boolean | no | no | "Whether users can pull changes from upstream when the branch is locked... Default: `false`." |

PR requirement with 0 approvals:
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/managing-a-branch-protection-rule : select "Require a pull request before merging"; "Optionally, to require approvals before a pull request can be merged, select **Require approvals**."
- For rulesets (not classic), the available-rules page says: "The pull request doesn't necessarily have to be approved, but it must be opened."

Admins: about-protected-branches: "By default, the restrictions of a branch protection rule don't apply to people with admin permissions to the repository or custom roles with the "bypass branch protections" permission." "Strict" is: "The branch **must** be up to date with the base branch before merging."

### (c) GET response to PUT request

| GET | PUT | Rule |
|---|---|---|
| `url`, every `*_url` | none | drop |
| `required_status_checks.strict` | `.strict` | copy (master `false`; main: `false`) |
| `.contexts`, `.checks` | `.contexts` | replaced by the constant, not copied |
| `.checks[].app_id` (integer or null) | `app_id` (integer only) | never send `null` |
| `enforce_admins.enabled` | `enforce_admins` | `true` |
| `required_pull_request_reviews` (key absent when off, as on master now) | object or null | `{"required_approving_review_count": 0}`; if present, also copy `dismiss_stale_reviews`, `require_code_owner_reviews`, `require_last_push_approval` |
| `restrictions` (absent here) | object or null, required | send `null`; if GET ever has it, abort (do not drop it silently) |
| `required_linear_history.enabled` | `required_linear_history` | copy |
| `allow_force_pushes.enabled` | `allow_force_pushes` | `false` |
| `allow_deletions.enabled` | `allow_deletions` | `false` |
| `block_creations.enabled` | `block_creations` | copy |
| `required_conversation_resolution.enabled` | same name | copy |
| `lock_branch.enabled` | `lock_branch` | copy |
| `allow_fork_syncing.enabled` | `allow_fork_syncing` | copy |
| `required_signatures.enabled` | not a PUT field (separate endpoint) | leave |

### Target payloads

`master`:

```json
{
  "required_status_checks": {"strict": false, "contexts": ["ticket-title", "backend-gate", "security-gate", "compose-gate"]},
  "enforce_admins": true,
  "required_pull_request_reviews": {"required_approving_review_count": 0},
  "restrictions": null,
  "required_linear_history": false,
  "allow_force_pushes": false,
  "allow_deletions": false,
  "block_creations": false,
  "required_conversation_resolution": false,
  "lock_branch": false,
  "allow_fork_syncing": false
}
```

`main`: the same, with `"contexts": ["backend-gate", "security-gate", "compose-gate"]`.

`contexts` only, no `checks`: it is the field the schema requires and it is in the docs' own example. See Unverified for sending both.

### (d) `gh api` with a stdin body

https://cli.github.com/manual/gh_api (read 2026-12-30):
- "To pass pre-constructed JSON or payloads in other formats, a request body may be read from file specified by `--input`. Use `-` to read from standard input. When passing the request body this way, any parameters specified via field flags are added to the query string of the endpoint URL."
- "The default HTTP request method is `GET` normally and `POST` if any parameters were added. Override the method with `--method`."

```python
subprocess.run(["gh", "api", "--method", "PUT", f"repos/{REPO}/branches/{branch}/protection", "--input", "-"],
               input=json.dumps(body), text=True, check=True)
```

### (e) Check context name

- workflow-syntax: "Use `jobs.<job_id>.name` to set a name for the job, which is displayed in the GitHub UI."
- troubleshooting-required-status-checks: "Every job in a workflow run creates its own check run automatically, in the correct check suite. Put the logic for your check in a dedicated job, and require that job's check."
- about-protected-branches: "make sure that job names are unique across all workflows."
- Observed: none of the 8 jobs on `origin/master` (`ci.yml` lines 32, 97, 128, 240, 272, 304, 325; `pr-ticket.yml` line 16) has `name:`, and the 8 required contexts equal the job ids. The workflow name (`CI`) is not part of the context.

So: give the four required jobs no `name:` (or `name:` equal to the id). The literal "context = `name`, else job id" sentence was not found (see Unverified).

`pr-ticket.yml:6-9` runs on `pull_request` to `master` only, so `ticket-title` never reports on a PR into `main`.

### (f) Ticket against arch

- Ticket section 3: "For `master` and `main`: pull request required with 0 approvals (no direct push), rules apply to administrators, no force push, no deletion." and "One `PUT .../branches/{branch}/protection` call per branch".
- `deep-dive/14-delivery-workflows.md` 14.3.1 point 1: "A pull request and all gates that exist are required, with no bypass, for administrators too: rulesets with empty `bypass_actors`. With classic protection, administrators can bypass by default".
- Point 6: "E7-T4 keeps both settings and the rulesets of `master` and `main` as code" and "If it becomes private: classic branch protection with "do not allow bypassing"."
- `16-everything-as-code.md` 16.4 step 15: "Until E7-T4, add each new gate to the branch rules of `master` and `main` by `gh api` (command in the PR); E7-T4 takes over the rules".

Recommendation: follow the ticket (classic PUT) until E7-T4. `master` already uses classic protection, step 15 says "branch rules by `gh api`", and `enforce_admins: true` removes the admin bypass that point 1 warns about. Rulesets now would leave two systems on `master` and go beyond the ticket and D1.

## For the plan

- Files: `.github/scripts/branch_rules.py`, `tests/ci/test_branch_rules.py`.
- Names: `REPO = "Keshav0375/FinAdvisor"`, `REQUIRED_CHECKS = ["ticket-title", "backend-gate", "security-gate", "compose-gate"]`; `main` filters out `ticket-title`.
- Traps:
  - `gh api` exits 1 on the `main` 404. Treat only status 404 with message "Branch not protected" as "no protection"; raise on anything else, otherwise a failed GET resets present values.
  - Send every PUT field explicitly, so the result does not depend on what PUT does with an omitted one.
  - The list is replaced: after the run the 7 old names are gone and `ticket-title` stays.
  - Run only after the three gates have run green (ticket order). A required check that never reports blocks PRs; open PRs must update from `master`. A PR into `main` needs the new workflows in its merge result.
  - With `enforce_admins: true` and the PR requirement, the owner's direct pushes to `master` and `main` will be rejected. A grep of `.github/workflows/` found no `git push` to them; other tools were not checked.
  - E7-T4 should remove the classic rules when it creates the rulesets.
- Tests with a stubbed `gh`: a fake master GET (with `strict: true` to prove it is kept), the 404 for main, another error that must raise, and the exact two payloads.

## Decisions

- D (proposed, for `decision.md`): classic protection by PUT until E7-T4, although arch 14.3.1 point 1 names rulesets (reason in (f)).
- `contexts` only in PUT. It is deprecated with no date; E7-T4 replaces the script.
- `main` gets `strict: false`, as on `master` (it has no present value).

## Unverified

- That the check context is the job `name` when set, else the job id: no literal docs sentence found. It is observed for jobs without `name:`.
- That classic protection with `required_approving_review_count: 0` rejects direct pushes: the docs cited show the PR setting with optional approvals, but the REST page has no explicit sentence. Confirm after the owner's run from the GET output (`required_pull_request_reviews` present).
- What the API does when `contexts` and `checks` are sent together, or `checks` with `contexts: []`.
- What PUT does with omitted optional fields, and whether it leaves `required_signatures` unchanged.
- How classic protection and rulesets combine if both exist (the E7-T4 trap).
- That `ticket-title` with `contexts` becomes pinned to GitHub Actions (now `app_id: null`); the docs sentence on `contexts` implies it.
- The PUT itself was not run (no setting may change).
