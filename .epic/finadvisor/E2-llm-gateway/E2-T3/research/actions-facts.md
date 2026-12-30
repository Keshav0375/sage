# E2-T3 GitHub Actions and git facts that ci_gate.py and the gate jobs rely on

All pages read 2026-12-30 (through WebFetch, so quotes are the excerpts it returned).
Short names: DOCS = https://docs.github.com/en/actions/reference/workflows-and-actions

## Answer

1. **`toJSON(needs)`**: an object keyed by the direct needed job ids; each value has `result` (`success`, `failure`, `cancelled`, `skipped`) and `outputs` (object of strings). `ci_gate.py` compares `needs["changes"]["outputs"].get("run")` with the string `"false"`, not a boolean. An output that evaluates to an empty string is absent, so use `.get`.
2. **Gate job**: without `always()` it is skipped when a needed job fails or is skipped, and a skipped job reports Success, so a red PR could merge. With `if: always()` it runs also when a need failed, was skipped or was cancelled, and must read `results` and exit 1 itself.
3. **`schedule`**: runs only from the default branch (`main`), on its latest commit; `github.event_name` is `schedule`, `github.ref` is `refs/heads/main`. **The weekly scan does not run after this ticket merges to `master` only.** It starts once `ci-security.yml` is on `main`, and then scans `main`'s code with `main`'s copy of the file, not `master`'s.
4. **Concurrency**: by default a newly queued run cancels the older pending run of the same group, whatever `cancel-in-progress` says (it governs the running one). `queue: max` is the opt-out. `github.workflow` is the workflow `name:` (the file path if there is no `name:`).
5. **`GITHUB_BASE_REF`**: set only for `pull_request` and `pull_request_target`. With checkout v4.2.2 and `fetch-depth: 0`, HEAD is the PR merge commit (`refs/pull/N/merge`, detached) and `origin/<base>` exists. So `git diff --name-only origin/$GITHUB_BASE_REF...HEAD` works.
6. **Renames**: detected by default in `git diff` (`diff.renames` = `true`), and `--name-only` then shows only the post-image (new) name. `--no-renames` turns detection off, so old and new path both show (as delete and add). `-z` prints raw paths with NUL terminators.
7. **`GITHUB_OUTPUT`**: one `name=value` line per output (`run=true`).
8. **Check name**: no literal docs sentence found. See Unverified.

## Evidence

### 1. needs
DOCS/contexts (needs context):
- `needs.<job_id>.result`: "The result of a job that the current job depends on. Possible values are `success`, `failure`, `cancelled`, or `skipped`."
- `needs.<job_id>.outputs`: "The set of outputs of a job that the current job depends on."
- `needs.<job_id>.outputs.<output name>` is typed `string`: "The value of a specific output for a job that the current job depends on."
- The section says only direct dependencies are included. Example shape: `{"build": {"result": "success", "outputs": {"build_id": "123456"}}, "deploy": {"result": "failure", "outputs": {}}}`

DOCS/workflow-syntax (`jobs.<job_id>.outputs`): "If an output evaluates to an empty string, the output is not set."

DOCS/expressions: toJSON "Returns a pretty-print JSON representation of `value`."

### 2. always() and skipped checks
- DOCS/workflow-syntax (`needs`): "If a job fails or is skipped, all jobs that need it are skipped unless the jobs use a conditional expression"
- same: "If you would like a job to run even if a job it is dependent on did not succeed, use the `always()` conditional expression"
- DOCS/expressions: always() "Causes the step to always execute, and returns `true`, even when canceled."
- https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/about-status-checks : "A job that is skipped will report its status as "Success"." and "It will not prevent a pull request from merging, even if it is a required check."
- https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks : "Use `always()` with `needs` for required checks that depend on other jobs." and "Successful check statuses are `success`, `skipped`, and `neutral`."
- Same page: a workflow skipped by path or branch filtering is different: "Associated checks stay in a "Pending" state and block merging." (hence no `paths:` under `on:`).

### 3. schedule
DOCS/events-that-trigger-workflows#schedule:
- "This event will only trigger a workflow run if the workflow file exists on the default branch."
- "Scheduled workflows will only run on the default branch."
- "Scheduled workflows run on the latest commit on the default branch."
- Table: GITHUB_SHA "Last commit on default branch", GITHUB_REF "Default branch".
- Also: "The `schedule` event can be delayed during periods of high loads of GitHub Actions workflow runs." / "If the load is sufficiently high enough, some queued jobs may be dropped." / "In a public repository, scheduled workflows are automatically disabled when no repository activity has occurred in 60 days."

DOCS/contexts: github.ref "The fully-formed ref of the branch or tag that triggered the workflow run." (branches: `refs/heads/<branch_name>`); github.event_name "The name of the event that triggered the workflow run." The values `refs/heads/main` and `schedule` follow from these two plus the table.

### 4. concurrency
- DOCS/workflow-syntax#concurrency: "This means that there can be at most one running job or workflow in a concurrency group at any time." / "By default, any existing `pending` job or workflow in the same concurrency group will be canceled" / "To also cancel any currently running job or workflow in the same concurrency group, specify `cancel-in-progress: true`." / "The combination of `queue: max` and `cancel-in-progress: true` is not allowed"
- https://raw.githubusercontent.com/github/docs/main/content/actions/concepts/workflows-and-actions/concurrency.md : "only one run can be pending in a concurrency group." / "any additional pending runs cancel the previous one."
- DOCS/contexts: github.workflow "The name of the workflow. If the workflow file doesn't specify a `name`, the value of this property is the full path" of the file.
- Present group: `ci.yml:15-16` `group: ci-${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}`, `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`.

### 5. GITHUB_BASE_REF and checkout
- https://raw.githubusercontent.com/github/docs/main/content/actions/reference/workflows-and-actions/variables.md : "The name of the base ref or target branch of the pull request in a workflow run." / "This is only set when the event that triggers a workflow run is either `pull_request` or `pull_request_target`."
- DOCS/events-that-trigger-workflows#pull_request: "`GITHUB_REF` is set to `refs/pull/PULL_REQUEST_NUMBER/merge`" / "`GITHUB_SHA` is the SHA of the merge commit on the merge branch"
- https://raw.githubusercontent.com/actions/checkout/v4.2.2/README.md : ref: "When checking out the repository that triggered a workflow, this defaults to the reference or SHA for that event." / fetch-depth: "Number of commits to fetch. 0 indicates all history for all branches and tags."
- https://raw.githubusercontent.com/actions/checkout/v4.2.2/src/ref-helper.ts : all-history refspec `['+refs/heads/*:refs/remotes/origin/*', tagsRefSpec]`, plus `+<commit>:refs/remotes/pull/<branch>` for pull refs; for `refs/pull/` the checkout ref is `refs/remotes/pull/${branch}`.
- https://git-scm.com/docs/git-diff : "`git diff A...B` is equivalent to `git diff $(git merge-base A B) B`."
- The repo already uses checkout v4.2.2 (`ci.yml:52`, SHA `11bd71901bbe5b1630ceea73d27597364c9af683`).
- Inference: the merge base of `origin/<base>` and the merge commit is the base commit that was merged, so the diff is the PR's changes even if the base has moved since.

### 6. git renames, -z
- https://raw.githubusercontent.com/git/git/master/Documentation/config/diff.adoc : diff.renames "Defaults to `true`." / "Note that this affects only `git diff` Porcelain like linkgit:git-diff[1] and linkgit:git-log[1]"
- https://git-scm.com/docs/git-diff : `--name-only` "Show only the name of each changed file in the post-image tree." / `--no-renames` "Turn off rename detection, even when the configuration file gives the default to do so." / `-z` "do not munge pathnames and use NULs as output field terminators." / "Without this option, pathnames with "unusual" characters are quoted as explained for the configuration variable `core.quotePath`"

### 7. GITHUB_OUTPUT
DOCS/workflow-commands: `echo "{name}={value}" >> "$GITHUB_OUTPUT"`. Multi-line form: `{name}<<{delimiter}`, `{value}`, `{delimiter}` (not needed for `run`).

### 8. check name
- DOCS/workflow-syntax: "Use `jobs.<job_id>.name` to set a name for the job, which is displayed in the GitHub UI."
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches : "make sure that job names are unique across all workflows." / "Using the same job name in multiple workflows can cause ambiguous status check results"
- troubleshooting page: "Every job in a workflow run creates its own check run automatically."

## For the plan

- Diff command: `git diff --name-only --no-renames -z origin/$GITHUB_BASE_REF...HEAD`, split on `\0`, argument list (no shell). Without `--no-renames`, a move from `backend/` to `docs/` gives `run=false`. Without `-z`, a non-ASCII path is quoted and no prefix matches. Add a rename sample to `test_changed_paths`.
- Decide PR-or-not from `GITHUB_EVENT_NAME == "pull_request"`; `GITHUB_BASE_REF` is empty otherwise. In a test, set it and create `refs/remotes/origin/<base>` in the temp repo (`git update-ref`), or keep the env var override proposed in tests-guards.md.
- Write `run=true` / `run=false` (lowercase) by appending to the file named in `GITHUB_OUTPUT`; the `changes` job must also map it under `jobs.changes.outputs.run`.
- Gate: `if: always()` on the job; fail closed on any `result` outside the allowed cases; a missing `outputs.run` must not count as `false`.
- Trap, concurrency: in a non-PR run the group key is `github.ref`, so on `main` a scheduled and a push run of `ci-security.yml` share a group; a pending one can be cancelled by the next. A running one is not. Harmless here (both run the same scan). On `master`, quick successive pushes leave the middle commit's run cancelled.
- Give the three files distinct `name:` values so their groups differ.
- Keep gate job ids equal to the required-check names and set no `name:` on gates (`backend-gate`, `security-gate`, `compose-gate`).
- Weekly scan: say in `docs/ci.md` that it is inactive until the file reaches `main`.

## Decisions

- None taken. The ticket already keeps `main` as default; whether to promote `ci-security.yml` to `main` belongs to the planner or the owner.

## Unverified

- (8) No literal sentence "the check is named after `jobs.<job_id>.name`, else the job id" was found. Searched: DOCS/workflow-syntax (first 200000 of 237732 characters), about-status-checks, both troubleshooting-required-status-checks pages (current and Enterprise 3.15), about-protected-branches, one web search. Behaviour is relied on by the ticket; confirm with the check names of the first PR run before `branch_rules.py` is run.
- What the FinAdvisor `main` branch holds today was not checked.
- Nothing was run; the checkout behaviour comes from the v4.2.2 source and README, not from a live job.
