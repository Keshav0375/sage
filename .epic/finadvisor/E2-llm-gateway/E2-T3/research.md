# E2-T3 research: split CI into backend, security and compose workflows with gates

Paths are relative to the worktree `context/.runtime/sde/worktrees/E2-T3/` unless they start with `arch/` (= `context/finadvisor/arch/`). Scope: PR 1 only (decision D1): no `changes` job and no `needs: changes` in any workflow file; `ci_gate.py` still implements and tests `changed` and `results`. Detail: `research/split-map.md`, `research/import-rules.md`, `research/branch-protection.md`, `research/tests-guards.md`, `research/actions-facts.md`. Nobody ran a test or a workflow; "passes today" comes from reading.

## Criteria

| # | Criterion | In this PR |
|---|---|---|
| 1 | Three files, no `ci.yml`; every present test of `test_ci_workflow.py` passes with the same name | yes |
| 2 | `test_gate_needs_all_jobs`, `test_no_workflow_path_filter`, each with bad samples | yes |
| 3 | `test_gate_results`, `test_changed_paths` | yes, on the script; no workflow calls `changed` yet |
| 4 | `test_workflow_basics` on every workflow file; `test_deploy_files_call_no_ingest_or_eval` | yes; needs fixes in `epic-flow.yml` and `pr-ticket.yml` |
| 5 | `test_changes_job_name` | yes, proven on text samples (no real `changes` job in PR 1) |
| 6 | `test_job_names_unique` | yes |
| 7 | `test_import_rules`, `test_bad_import_fails`; `backend-static` runs the file | yes |
| 8 | `test_move_has_no_path_skip` | yes; `test_work_jobs_need_changes` is PR 2 (follow-up) |
| 9 | Three `test_branch_rules.py` tests with a stubbed `gh`; live output with `enforce_admins: true` | tests yes; live output is the owner's follow-up (D1) |
| 10 | `test_expected_major_file_holds_17`, `test_real_repo_is_clean`, `check_pg_major.sh` against PG17 | yes; the last one in CI job `backend-integration` |

## Code today

### Jobs of `.github/workflows/ci.yml` (shown name = job id; no job has `name:`)

| Job id | Lines | Services | Top-level env used | Goes to |
|---|---|---|---|---|
| `backend-static` | 32-95 | none | `PYTHON_VERSION`, `POETRY_VERSION` | `ci-backend.yml` |
| `backend-unit` | 97-126 | none | same two | `ci-backend.yml` |
| `backend-integration` | 128-238 | `postgres` (`pgvector/pgvector:0.8.5-pg17`), `kafka` (`apache/kafka:4.4.0`) | same two | `ci-backend.yml` |
| `compose` | 240-270 | none | none | `ci-compose.yml` (no top-level `env`) |
| `pip-audit` | 272-302 | none | same two, `POETRY_PLUGIN_EXPORT_VERSION`, `PIP_AUDIT_VERSION` | `ci-security.yml` |
| `gitleaks` | 304-323 | none | `GITLEAKS_VERSION`, `GITLEAKS_SHA256` | `ci-security.yml` |
| `trivy` | 325-346 | none | `TRIVY_VERSION`, `TRIVY_SHA256` | `ci-security.yml` |

Job-level `env` moves unchanged: static 37-46, unit 100-102, integration 172-188, compose 245-248 and its teardown step 263-270. Triggers are at 3-7, permissions 10-11, concurrency 14-16, top-level env 18-29. Exact `env` blocks: `research/split-map.md` (a).

### Every reference to `ci.yml` (grep `ci\.yml`, hidden files included: 11 hits in 7 files)

| Place | Action |
|---|---|
| `backend/tests/test_check_no_litellm.py:70` | change to `ci-backend.yml` |
| `docs/ci.md:3` | change |
| `docs/repo-layout.md:20` | change |
| `scripts/check_no_litellm.sh:10` (comment), `:15` (allowlist) | change to `ci-backend.yml` |
| `scripts/check_pg_major.sh:11` (comment), `:20` (default) | change to `ci-backend.yml` |
| `tests/ci/test_check_pg_major.py:41` | keep: a temp file name passed through `CHECK_WORKFLOW_FILE` (line 54) |
| `tests/ci/test_ci_workflow.py:1`, `:17`, `:34` | change |

The workflow name `CI`: `ci.yml:1` (goes away), `docs/ci.md:3,80,114` (change). `README.md` and `CLAUDE.md` do not name `ci.yml`; their "CI" is generic (`README.md:7,26,87,94`, `CLAUDE.md:11,31,77,78,104`): keep. No image label, badge or `workflow_run` names the workflow; no hit in `Makefile`, `.trivyignore`, `.gitleaks.toml`, compose files or Dockerfiles.

### Present files against the new rules

| Rule | `ci.yml` | `epic-flow.yml` | `pr-ticket.yml` |
|---|---|---|---|
| top-level permissions | read (10-11) | read (17-18) | write scopes (11-13): breaks a read-only rule |
| concurrency group | 14-16 | present (13-15) | **missing: breaks `test_workflow_basics`** |
| `timeout-minutes` per job | all | 23 | 18 |
| pinned actions | all | **line 25 `actions/checkout@v4`: breaks `test_workflow_basics`** | no `uses` |
| unique shown job names | 7 ids | `flow` | `ticket-title` |

No file breaks `test_job_names_unique`.

### Present test names of `tests/ci/test_ci_workflow.py` (20; class `WorkflowPolicyTest`; all stay)

"Per file" = the three new files, one by one. "Joined" = all three texts together.

| Test (line) | After the split |
|---|---|
| `test_triggers_are_pull_request_and_push_to_main_and_master` (39) | per file; `schedule:` stands after `push:` |
| `test_top_level_permissions_are_read_only` (43) | per file |
| `test_concurrency_cancels_superseded_pull_request_runs` (48) | per file |
| `test_every_job_is_present` (51) | `job_block` finds the job in its file; add the gates to `JOBS` |
| `test_removed_v2_jobs_stay_out` (55) | joined |
| `test_every_job_has_a_timeout` (58) | as is |
| `test_every_uses_is_pinned_to_a_full_sha_with_a_tag_comment` (62) | joined (`>= 6` uses would fail per file) |
| `test_installs_come_from_lock_files` (68) | joined for the negatives, blocks as is |
| `test_no_dev_extra_anywhere_under_github` (77) | as is |
| `test_eval_gate_workflow_is_gone` (82) | as is |
| `test_static_job_runs_model_check_and_tooling` (85) | as is, plus `tests/unit/test_import_rules.py` in the tuple |
| `test_unit_job_excludes_integration` (99) | as is |
| `test_integration_job_requires_services_and_checks_skips_and_major` (102) | as is |
| `test_postgres_image_matches_compose_and_major_file` (119) | joined (security and compose name no pgvector image) |
| `test_integration_password_expression_is_the_same_in_service_and_env` (127) | as is |
| `test_no_secrets_context_and_no_gitleaks_ignore` (141) | joined, the three new files only (`pr-ticket.yml:32`, `epic-flow.yml:29` use `secrets.`) |
| `test_security_jobs_fail_on_a_finding_and_scan_what_the_ticket_names` (145) | joined for lines 149-150, blocks as is |
| `test_gitleaks_config_extends_the_defaults` (161) | as is |
| `test_trivy_ignore_entries_have_an_expiry_and_a_reason` (164) | as is |
| `test_compose_teardown_names_the_compose_file` (173) | as is |

### Backend imports among `api`, `llm_gateway`, `retrieval`, `chat_pipeline`

`backend/src/llm_gateway/` and `backend/src/chat_pipeline/` do not exist yet. All imports that touch the two others:

- Into `api`: only `backend/src/main.py:117` (`from src.api.probes import router as probes_router`, inside `create_app()`).
- Out of `api`: `backend/src/api/probes.py:13-15` (config, db.rls, model_lifecycle).
- Into `retrieval`: only from inside it: `embeddings.py:22`, `gate.py:18`, `rerank.py:12`, `rerank.py:13`, `retriever.py:20`.
- Out of `retrieval`: `embeddings.py:21`, `gate.py:17`, `rerank.py:11`, `retriever.py:19` (config), `generations.py:23` (db.rls), `retriever.py:18` (auth.principal).
- No relative import, no `TYPE_CHECKING` block, no `importlib`. One string import, `src.main:app` in `backend/src/entrypoint.py:70`, targets none of the four.

### Branch protection, read 2026-12-30 (GET only)

- `master`: classic protection. Full JSON: `research/branch-protection.md` (a); put it in the PR text. Values: `required_status_checks.strict: false`; contexts `compose`, `ticket-title`, `backend-static`, `backend-unit`, `backend-integration`, `pip-audit`, `gitleaks`, `trivy`; `enforce_admins`, `required_signatures`, `required_linear_history`, `allow_force_pushes`, `allow_deletions`, `block_creations`, `required_conversation_resolution`, `lock_branch`, `allow_fork_syncing` all `enabled: false`; no `required_pull_request_reviews` and no `restrictions` key.
- `main`: exit 1, `gh: Branch not protected (HTTP 404)`, body `{"message":"Branch not protected","documentation_url":"https://docs.github.com/rest/branches/branch-protection#get-branch-protection","status":"404"}`.
- Rulesets: `[]`. Repo: public, default branch `main`, `allow_auto_merge` and `delete_branch_on_merge` true.

So all 8 checks required now still report after this PR (same job ids), and the PR can merge without a settings change.

## Arch rules

`arch/deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079`:
- Point 2: each PR workflow always starts, no `paths` filter. "`ci-security.yml` and `ci-compose.yml` always run all their jobs and have no `changes` job." Backend paths: `backend/`, `docs/contracts/`, `prompts/`, `eval/`, `warehouse/`. "A change of a workflow file starts all jobs of that workflow."
- Point 3: gate has `if: always()` and `needs` = all jobs of the file; "`failure`, `cancelled` or an unexpected `skipped` fails it."
- Point 4: "Required checks: `ticket-title` and the gates only." "Job names are unique over all files."
- Point 5: "In PR 1 the moved jobs have no `needs: changes` and always run."
- Point 7: read-only `permissions` by default, `timeout-minutes` on each job, a concurrency group (PR checks cancel the older run), actions pinned by SHA.
- Point 8: "no file named `deploy-*` or `_deploy` calls `index.yml` or `eval-run.yml`, and these two call no deploy file."

`arch/deep-dive/17-frontend.md#172-module-tree-and-import-rules`: "nothing imports `src/api` except `main.py`; `llm_gateway` and `retrieval` import neither `chat_pipeline` nor each other's internals (only `interfaces.py` or `types.py`). ASSUMPTION for the exact list; E2-T3 adds it in job `backend-static` and fixes the list from the code."

`arch/deep-dive/16-everything-as-code.md#164-manual-steps` step 15: "Until E7-T4, add each new gate to the branch rules of `master` and `main` by `gh api` (command in the PR); E7-T4 takes over the rules".

`arch/deep-dive/14-delivery-workflows.md#145a-per-workflow-contract`: PR CI has no AWS role, service containers only, and "blocks merge" on failure.

## Library facts

GitHub docs and git docs, read 2026-12-30. URLs and full quotes: `research/actions-facts.md`, `research/branch-protection.md`.

- `toJSON(needs)`: `{"<job_id>": {"result": "...", "outputs": {...}}}`, `result` is `success`, `failure`, `cancelled` or `skipped`; output values are strings. "If an output evaluates to an empty string, the output is not set." So `run` can be absent.
- A skipped job "will report its status as "Success"", so a gate without `if: always()` lets a red PR merge.
- `schedule`: "Scheduled workflows will only run on the default branch." **After the merge to `master` the weekly scan does not run.** It starts when `ci-security.yml` is on `main`, and then scans `main`.
- Concurrency: "By default, any existing `pending` job or workflow in the same concurrency group will be canceled". `github.workflow` is the workflow `name:`, so three distinct names give three groups with the present `group:` line.
- `GITHUB_BASE_REF` is set only on `pull_request` and `pull_request_target`. With checkout v4.2.2 and `fetch-depth: 0`, HEAD is the PR merge commit and `origin/<base>` exists.
- `git diff`: `diff.renames` "Defaults to `true`", and `--name-only` shows only the new name. `--no-renames` shows both paths; `-z` gives raw paths with NUL ends.
- `PUT /repos/{owner}/{repo}/branches/{branch}/protection` (API version 2026-03-10). Required body fields, null allowed: `required_status_checks`, `enforce_admins`, `required_pull_request_reviews`, `restrictions`. Quotes:
  - `required_status_checks`: "Require status checks to pass before merging. Set to `null` to disable."
  - `strict`: "Require branches to be up to date before merging."
  - `contexts` (required inside the object): "Closing down notice: The list of status checks to require in order to merge into this branch." No removal date. `checks[]` is optional: "The list of status checks to require in order to merge into this branch."
  - `enforce_admins`: "Set to `true` to enforce required status checks for repository administrators. Set to `null` to disable."
  - `required_pull_request_reviews`: "Require at least one approving review on a pull request, before merging. Set to `null` to disable." Its `required_approving_review_count`: "Use a number between 1 and 6 or 0 to not require reviewers."
  - `restrictions`: "User, app, and team `restrictions` are only available for organization-owned repositories. Set to `null` to disable."
  - `allow_force_pushes`: "Set to `true` to allow force pushes. Set to `false` or `null` to block force pushes. Default: `false`."
  - `allow_deletions`: "Set to `false` to prevent deletion of the protected branch. Default: `false`."
  - Optional booleans to keep: `required_linear_history`, `block_creations`, `required_conversation_resolution`, `lock_branch`, `allow_fork_syncing`. Full field table: `research/branch-protection.md` (b).
- `gh api --method PUT <path> --input -` reads the JSON body from stdin ("Use `-` to read from standard input").
- Pins: `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2` (`ci.yml:52`), `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0` (`ci.yml:55`).

## Files to change

| File | Change |
|---|---|
| `.github/workflows/ci-backend.yml` (new) | jobs `backend-static`, `backend-unit`, `backend-integration`, `backend-gate`; new step in `backend-static`: `poetry run pytest tests/unit/test_import_rules.py -q` |
| `.github/workflows/ci-security.yml` (new) | jobs `pip-audit`, `gitleaks`, `trivy`, `security-gate`; `schedule:` after `push:` |
| `.github/workflows/ci-compose.yml` (new) | jobs `compose`, `compose-gate` |
| `.github/workflows/ci.yml` | delete |
| `.github/workflows/epic-flow.yml:25` | the checkout pin above; it already has a concurrency group |
| `.github/workflows/pr-ticket.yml` | add `concurrency:` with `group: pr-ticket-${{ github.event.pull_request.number }}` and `cancel-in-progress: true`; nothing else |
| `.github/scripts/ci_gate.py` (new) | `changed`, `results` |
| `.github/scripts/branch_rules.py` (new) | one GET and one PUT per branch |
| `scripts/check_pg_major.sh:11,20` | default `ci-backend.yml` |
| `scripts/check_no_litellm.sh:10,15`, `backend/tests/test_check_no_litellm.py:70` | `ci-backend.yml` |
| `backend/tests/unit/test_import_rules.py` (new) | the rules below |
| `tests/ci/test_ci_workflow.py` | three files; `test_move_has_no_path_skip` |
| `tests/ci/test_workflow_rules.py`, `tests/ci/test_branch_rules.py` (new) | below |
| `docs/ci.md` | lines 1-9, 11-27, 41-42, 63-76, 80, 114; new section on gates and branch rules. Keep the result tables (56-61, 97-104, 123-125): they are history |
| `docs/repo-layout.md` | lines 20, 21, 23 |

No change: `Makefile`, `README.md`, `CLAUDE.md`, `.env.example`, `backend/src/**`, `docker-compose.yml`, `tests/ci/test_check_pg_major.py`, `tests/ci/test_epic_flow.py`.

**Gate job** (all three): `if: always()`, `needs: [<all other jobs of the file>]`, `runs-on: ubuntu-24.04`, `timeout-minutes`, the pinned checkout, then a step with `env: NEEDS: ${{ toJSON(needs) }}` that runs `python3 .github/scripts/ci_gate.py results`. No `name:`, so the check name is the job id.

**`ci_gate.py changed`**: any `GITHUB_EVENT_NAME` other than `pull_request` gives `run=true`. Else run `git diff --name-only --no-renames -z origin/$GITHUB_BASE_REF...HEAD` with an argument list, split on NUL. Test the backend prefixes first, then `frontend/`, `docs/`, `.md`; anything else gives `run=true`. Append `run=true|false` to the file named in `GITHUB_OUTPUT`. A git error exits non-zero.

**`ci_gate.py results`**: parse `NEEDS`. Exit 0 only if every job is `success`, or is `skipped` while `changes` is present, `success`, and its `outputs.run` is exactly the string `"false"`. Missing, empty or invalid `NEEDS`, `{}`, and a missing `run` output exit 1.

**`branch_rules.py`**: constant `REQUIRED_CHECKS = ("ticket-title", "backend-gate", "security-gate", "compose-gate")`; `main` leaves out `ticket-title`. Per branch: GET; only a 404 with "Branch not protected" means "no protection", any other error stops before a PUT. Body for `master` now:

```json
{"required_status_checks": {"strict": false, "contexts": ["ticket-title", "backend-gate", "security-gate", "compose-gate"]},
 "enforce_admins": true, "required_pull_request_reviews": {"required_approving_review_count": 0}, "restrictions": null,
 "required_linear_history": false, "allow_force_pushes": false, "allow_deletions": false, "block_creations": false,
 "required_conversation_resolution": false, "lock_branch": false, "allow_fork_syncing": false}
```

`main`: the same without `ticket-title`. Keep from GET: `strict` and the `.enabled` value of the five optional booleans that the script does not set. GET wraps values as `{"enabled": x}`, PUT takes `x`. If GET has `required_pull_request_reviews`, also copy its `dismiss_stale_reviews`, `require_code_owner_reviews`, `require_last_push_approval`. If GET has `restrictions`, stop instead of dropping it.

**Import rules** (scan `backend/src/**/*.py` only; all pass today, no allowlist):
- R1: only `src/main.py` and files under `src/api/` import `src.api` or below.
- R2: `src/llm_gateway/` never imports `src.chat_pipeline`; from `src.retrieval` only `.interfaces` and `.types`.
- R3: `src/retrieval/` never imports `src.chat_pipeline`; from `src.llm_gateway` only `.interfaces` and `.types`.
- `ast.walk`, so imports in functions and under `TYPE_CHECKING` count. `from M import n` is the target `M.n`; resolve relative imports. Algorithm and bad samples per rule: `research/import-rules.md`.
- Style: `backend/tests/unit/test_retrieval_static.py`. Guard against an empty scan: assert that the scan sees `src.api.probes` in `src/main.py`.

## Tests

| # | Test | Proof and samples |
|---|---|---|
| 1 | `tests/ci/test_ci_workflow.py` (20 names above) | the three real files |
| 2 | `tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs` | real `ci-*.yml`; bad: one job missing in `needs`, no `if: always()` |
| 2 | `::test_no_workflow_path_filter` | real files; bad: `paths:` and `paths-ignore:` under `on:` |
| 3 | `::test_gate_results` | subprocess with `NEEDS`; every case of the ticket, plus empty `NEEDS` and a missing `run` output |
| 3 | `::test_changed_paths` | temp git repo with `refs/remotes/origin/master`; every path of the ticket, a move from `backend/` to `docs/` (true), push event (true), git error (non-zero) |
| 4 | `::test_workflow_basics` | every file in `.github/workflows/`; bad samples per rule; `pr-ticket.yml` exception below |
| 4 | `::test_deploy_files_call_no_ingest_or_eval` | text samples only; no deploy file exists |
| 5 | `::test_changes_job_name` | text samples; the loop over real files is empty in PR 1 |
| 6 | `::test_job_names_unique` | real files; bad: two samples with one shown name |
| 7 | `backend/tests/unit/test_import_rules.py::test_import_rules`, `::test_bad_import_fails` | `backend/src`; planted files in `tmp_path` |
| 8 | `tests/ci/test_ci_workflow.py::test_move_has_no_path_skip` | none of the 7 moved jobs has `needs:`; no `changes` job |
| 9 | `tests/ci/test_branch_rules.py::test_payload_master`, `::test_payload_main_has_no_ticket_title`, `::test_required_checks_are_job_ids` | stub `gh`; GET with `strict: true` proves "keep"; 404 for `main`; another error stops with no PUT |
| 10 | `tests/ci/test_check_pg_major.py::RepoFilesTest::test_expected_major_file_holds_17`, `backend/tests/test_check_no_litellm.py::test_real_repo_is_clean`, `scripts/check_pg_major.sh` | existing; the script runs in `backend-integration` |

House patterns (stdlib `unittest` in `tests/ci`):
- Import a script: `tests/ci/test_epic_flow.py:7-12`, `spec_from_file_location` with `sys.dont_write_bytecode = True` around `exec_module`.
- Stub a program: `tests/ci/test_check_pg_major.py:24-60`, a fake executable in a temp dir and an explicit `env`. No `gh` stub exists yet; put the fake `gh` first in `PATH` and record its argv and stdin.
- Temp git repo: `backend/tests/test_check_no_litellm.py:18-38`.
- Never inherit `os.environ` for `ci_gate.py`: these tests run inside a GitHub job with a real `GITHUB_OUTPUT`.

Traps:
1. `job_block` (`test_ci_workflow.py:32`) must search one file at a time. In joined text the last job of a file runs into the next file.
2. A `.pyc` under `.github/scripts` breaks `test_no_dev_extra_anywhere_under_github`, which reads every file there as text.
3. A job splitter must start after `^jobs:`; else `push:` looks like a job. A shown job name is `name:` at 4 spaces, not `- name:`.
4. Block text includes comments up to the next job key. A comment that repeats the counted strings of lines 157 and 175, or `LLM_MODEL` after `backend-static`, breaks a test.
5. The word LiteLLM may not appear in `docs/ci.md`, the new scripts, the new tests or the two other workflows (`git grep` in `check_no_litellm.sh:28`). It sees tracked files only: run it after `git add`.
6. No test covers the default path in `check_pg_major.sh:20`; a wrong value shows only in CI.

Guards checked that cannot fail: `test_service_gate.py` (counts integration tests only), `test_settings.py`, `test_no_hardcoded_models.py`, `test_retrieval_static.py`, `check_compose.sh`.

## Same-file risk

- E2-T3 has no `not_together_with` in `epico.md`. E2-T1 can run beside it; T1 is a spike and names none of these files.
- E2-T4, E2-T5, E2-T6 and E2-T10 edit `ci-backend.yml`, `tests/ci/*` or `docs/ci.md` later; they depend on this ticket directly or through T5.
- An open PR that still has `ci.yml` must update from `master` after this merge.

## Decisions

1. **Classic protection by PUT, not rulesets.** Arch 14.3.1 point 1 names rulesets; the ticket and 16.4 step 15 say `gh api` until E7-T4. `master` already uses classic protection, and `enforce_admins: true` closes the admin bypass that point 1 warns about.
2. **`contexts` only in the PUT.** The schema requires it. It is closing down with no date, and E7-T4 replaces the script.
3. **`main` gets `strict: false`**, as on `master`; it has no present value.
4. **`pr-ticket.yml` keeps its write permissions.** `test_workflow_basics` wants a read-only top-level `permissions:` in every file, with one named exception for `pr-ticket.yml`. Reason: the ticket allows no other change to that file, and the arch says "by default".
5. **Base of `changed` is `origin/$GITHUB_BASE_REF`**, which GitHub sets by itself, so no new variable is needed.
6. **`--no-renames -z`** in the diff, else a move out of `backend/` gives `run=false`. An empty file list gives `run=true` (the ticket does not cover it; running is the safe side).
7. **Weekly time**: any fixed weekly cron, for example `0 6 * * 1`. ASSUMPTION; no source gives a time.
8. **String imports are not checked** by the import test; none targets the four packages today.
9. **For E2-T8 and E2-T9**: `retrieval` may not import `KongTransport` from `llm_gateway.transport`. Use a `Protocol` in `llm_gateway/types.py`; `main.py` passes the real object. The executor should copy this to `decision.md`.

Follow-ups for the executor, in this order: the first PR run shows the check names `backend-gate`, `security-gate`, `compose-gate` green; merge; the owner runs `python3 .github/scripts/branch_rules.py` and saves its output and both GETs; then PR 2 (`changes` job, path skip, `test_work_jobs_need_changes`). Say in `docs/ci.md` that the weekly scan is inactive until `ci-security.yml` is on `main`.

## Unverified

- The check name of a job without `name:` is its job id: no literal docs sentence. Observed: the 8 required contexts on `master` equal the job ids. Confirm on the first PR run, before the owner's step.
- Classic protection with 0 approvals rejects a direct push: the docs show the setting, but no explicit sentence. Confirm with the GET after the owner's run.
- The PUT was not run (D1). Demo value: a stub `gh` with the GET JSON of 2026-12-30.
- What PUT does with omitted fields: not found, so the script sends every field.
- Whether a cancelled older `ticket-title` run can block a PR after a newer green run on the same commit: not checked. The arch asks for this cancel rule.
- Import rules for `llm_gateway` and `chat_pipeline` pass because the packages do not exist yet; the bad samples prove the rule.
