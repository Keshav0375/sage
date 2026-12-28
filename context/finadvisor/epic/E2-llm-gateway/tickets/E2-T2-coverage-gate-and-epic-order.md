---
key: "E2-T2"
title: "Add the coverage gate to CI and E9 to the epic order"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: []
arch_refs: ["deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079", "deep-dive/17-frontend.md#172-module-tree-and-import-rules", "deep-dive/16-everything-as-code.md#164-manual-steps"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Split `ci.yml` into three PR workflows with one gate job each, add a coverage gate, protect `master` and `main`, and put E9 in the epic order.

## Description
Paths are in the FinAdvisor repo. This ticket implements arch 14.3 ("A pull request cannot merge unless all pass") with the workflow split of decision v3.4, addendum 2 (ADR-079: one workflow for one job). Where 14.3 still says "One workflow, `ci.yml`", the addendum wins. Job ids stay as they are (`backend-static`, `backend-unit`, `backend-integration`, `compose`, `pip-audit`, `gitleaks`, `trivy`), so the present required checks still report during the change.

**1. Split `.github/workflows/ci.yml`, then delete it.** Do the move in two PRs (14.3.1 point 5):
- PR 1 moves the jobs and deletes `ci.yml`, adds the gates, and has no path skip: no `changes` job, no `needs: changes`, every moved job always runs. After the merge, make the gates required and remove the old names from the required list (section 4). Open PRs then update from `master`.
- PR 2, only after the gates are required, adds the `changes` jobs and the path skip.

Move the jobs as they are (steps, env, services, pinned tool versions and checksums, pip-audit exceptions). Each file needs only its own `env` values.

| File | Starts on | Jobs |
|---|---|---|
| `ci-backend.yml` | PR and push to `main`, `master` | `changes`, `backend-static`, `backend-unit`, `backend-integration`, `coverage`, `backend-gate` |
| `ci-security.yml` | PR, push, weekly `schedule` | `pip-audit`, `gitleaks`, `trivy`, `security-gate` |
| `ci-compose.yml` | PR and push | `changes`, `compose`, `compose-gate` |

No `paths:` or `paths-ignore:` filter under `on:`. A required check that never starts blocks the PR. Each file has `permissions: contents: read`, a concurrency group (cancel only superseded PR runs), `timeout-minutes` on each job, and actions pinned to a full SHA with a tag comment.

**2. One script for path detection and gates: `.github/scripts/ci_gate.py`** (stdlib only).
- `ci_gate.py changed`: for a PR, reads `git diff --name-only <base>...HEAD` (the job uses `fetch-depth: 0`) and writes `run=true|false` to `GITHUB_OUTPUT`. `run=false` only when every changed file is under `frontend/` or `docs/`, or ends in `.md`. `warehouse/` is a backend path: a changed file under it always gives `run=true`. An unknown path runs the jobs. Push and schedule always give `run=true`. A git error fails the job.
- The work jobs of `ci-backend.yml` and `ci-compose.yml` use `needs: changes` and `if: needs.changes.outputs.run == 'true'`. `ci-security.yml` never skips.
- `ci_gate.py results`: reads `NEEDS` (`${{ toJSON(needs) }}`) and passes only as 14.3.1 point 3 says: `changes` (where the file has one) is `success`, and each other job is `success`, or is `skipped` and `changes` gave `run=false`. `failure`, `cancelled` or an unexpected `skipped` (also any `skipped` in a file with no `changes` job) exits 1.
- Each `changes` job has the job id `changes` and the shown name `<part>-changes` (`backend-changes`, `compose-changes`). This also holds for later gate workflows.
- Each gate job has `if: always()`, lists every other job of its file in `needs`, and runs `ci_gate.py results`.

**Backend import check** (17.2), in job `backend-static`: `backend/tests/unit/test_import_rules.py` (Python `ast`, no new package). Nothing imports `src/api` except `main.py`; `llm_gateway` and `retrieval` import neither `chat_pipeline` nor each other's internals (only `interfaces.py` or `types.py`). ASSUMPTION for the exact list; fix it from the code.

**3. Coverage in `ci-backend.yml`.** `pytest-cov==7.1.0` is already a dev dependency. Add `diff-cover` to the dev group with an exact pin (the version `poetry add` selects) for the changed-lines limit.
- `backend/pyproject.toml`: `[tool.coverage.run]` with `source = ["src"]` and `relative_files = true`; `[tool.coverage.report] fail_under = 80`.
- `backend-unit` runs pytest with `COVERAGE_FILE=.coverage.unit` and `--cov`; `backend-integration` does the same with `.coverage.integration`. The existing `-m` filters, `tee` and skip check stay. Each job uploads its data file as an artifact (`include-hidden-files: true`; the file name starts with a dot). A missing file fails the upload (`if-no-files-found: error`).
- Job `coverage` needs both jobs, downloads both artifacts and runs `backend/scripts/coverage_gate.sh [base-ref]`: `coverage combine`, `coverage report` (total limit), `coverage xml`, and, when a base ref is given (PR only), `diff-cover coverage.xml --compare-branch=<base-ref> --fail-under=90`. The job uses `fetch-depth: 0`.
- Both limits are ASSUMPTIONS: 80% of lines for unit and integration together, 90% of changed lines in a PR. First measure the present combined value and write it in the PR. If it is lower than 80, set `fail_under` to the present value (rounded down). The limit only goes up.

**4. Branch rules: `.github/scripts/branch_rules.py`** (stdlib only, calls `gh api`, run by hand with the owner's `gh` login; no AWS).
- One constant holds the required checks: `ticket-title`, `backend-gate`, `security-gate`, `compose-gate`. Later tickets add their gate to it (E2-T3, E3-T1, E5-T1, E7-T5).
- For `master` and `main`: pull request required with 0 approvals (no direct push), rules apply to administrators, no force push, no deletion. `main` does not require `ticket-title`, because `pr-ticket.yml` runs only for PRs into `master`, so the check would never start.
- One `PUT .../branches/{branch}/protection` call per branch replaces the old list with the new one, so there is no moment without test checks. Before the first run, write the present protection JSON in the PR and keep its other values (for example `strict`).
- Manual step until E7-T4 takes it over (16.4): the owner makes the new gate required by `gh api`: run this script by hand (command in the PR). Order: merge PR 1 after a green run of the three gates, run the script, then open PR 2.
- Delete-branch-on-merge and auto-merge are already on; E7-T4 takes all these settings over into `terraform/github`.

**5. Epic order.** Append the E9 epic issue number to `ORDER` in `.github/scripts/epic_flow.py` and its comment. The number comes from the publish step of the tickets. Do not guess it.

**6. Follow the rename.**
- `tests/ci/test_ci_workflow.py`: read the three files; keep every present test name and assertion. The top-level permission, concurrency, timeout and pin checks cover all three.
- `scripts/check_pg_major.sh`: default workflow is `.github/workflows/ci-backend.yml`.
- `scripts/check_no_litellm.sh` and `backend/tests/test_check_no_litellm.py`: allowlist `ci-backend.yml` in place of `ci.yml`.
- `docs/ci.md` and `docs/repo-layout.md`: the new files, the gates, the coverage limits and the branch rules.
- `pr-ticket.yml`: add a concurrency group. `epic-flow.yml`: pin `actions/checkout` to a full SHA. No other change to them.

**7. `tests/ci/test_workflow_rules.py`** (stdlib unittest, text checks, no YAML parser). Gate rules apply to `ci-*.yml` and `eval-smoke.yml`, so later files are checked with no edit. The deploy rule covers `deploy-*.yml` and `_deploy*.yml`; no such file exists yet, so the test proves the rule on a bad text sample.

Out of scope: `ci-kong.yml` (E2-T3), `ci-frontend.yml` and npm audit (E3), the API contract job (E3-T2), `eval-smoke.yml` (E5-T1), `ci-infra.yml` (made by E7-T3, widened by E7-T5), deploy, indexing and evaluation workflows, `terraform/github` (E7-T4).

## Tests
- Unit: `backend/tests/unit/test_coverage_gate.py`, `backend/tests/unit/test_import_rules.py`, `backend/tests/test_check_no_litellm.py`.
- Integration: none. This ticket touches no Postgres, Valkey, Kong or S3 code; the present integration tests only gain coverage flags.
- Plan / workflow: `tests/ci/test_workflow_rules.py`, `tests/ci/test_ci_workflow.py`, `tests/ci/test_branch_rules.py`, `tests/ci/test_epic_flow.py`, `tests/ci/test_check_pg_major.py`.

## Acceptance criteria
- [ ] Given the three new files and no `ci.yml`, `tests/ci/test_ci_workflow.py::WorkflowPolicyTest::test_every_job_is_present` and `::test_top_level_permissions_are_read_only` pass, and every other present test of that file passes with the same name.
- [ ] `tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs` passes and fails on a sample where one job is missing from a gate's `needs` or a gate has no `if: always()`. `::test_no_workflow_path_filter` fails on a sample with `paths:` under `on:`.
- [ ] `tests/ci/test_workflow_rules.py::test_gate_results`: all `success`, or `skipped` with `changes` `success` and `run=false`, give exit 0; `failure`, `cancelled`, a failed `changes`, and `skipped` with `run=true` or with no `changes` job give exit 1. `::test_changed_paths`: only `docs/` and `.md` files give `run=false`; `backend/`, `warehouse/` (also a `.md` file there), `.github/`, `docker-compose.yml`, an unknown path and a push event give `run=true`.
- [ ] `tests/ci/test_workflow_rules.py::test_workflow_basics` passes for every file in `.github/workflows/` (permissions, concurrency group, time limit per job, pinned actions). `::test_deploy_files_call_no_ingest_or_eval` passes and fails on a deploy sample that calls `index.yml` or `eval-run.yml`.
- [ ] `backend/tests/unit/test_coverage_gate.py::test_combine_counts_both_jobs` (two data files, each below the limit, together pass), `::test_total_below_limit_fails` and `::test_uncovered_changed_lines_fail` pass. The last one runs `coverage_gate.sh` in a temporary git repo with the same `relative_files` layout and fails if diff-cover reports no lines.
- [ ] `tests/ci/test_workflow_rules.py::test_changes_job_name`: each `changes` job of a gate workflow is shown as `<part>-changes`.
- [ ] `backend/tests/unit/test_import_rules.py::test_import_rules` passes on the code and `::test_bad_import_fails` fails a bad sample; job `backend-static` runs the file.
- [ ] `tests/ci/test_ci_workflow.py::test_move_has_no_path_skip` passes in PR 1 (no moved job has `needs: changes`); PR 2 replaces it with `::test_work_jobs_need_changes` and is opened after the gates are required (`gh api` output in PR 2).
- [ ] The `coverage` job log of the PR shows the combined total and the diff-cover result, and the PR states the value measured before the limit was set.
- [ ] `tests/ci/test_branch_rules.py::test_payload_master`, `::test_payload_main_has_no_ticket_title` and `::test_required_checks_are_job_ids` pass with a stubbed `gh`. The output of `python3 .github/scripts/branch_rules.py` and of `gh api repos/Keshav0375/FinAdvisor/branches/{master,main}/protection` in the PR shows the required checks and `enforce_admins: true`.
- [ ] `tests/ci/test_epic_flow.py::test_order_ends_with_e9` passes (ten entries, the E9 epic issue number last). `tests/ci/test_check_pg_major.py::RepoFilesTest::test_expected_major_file_holds_17`, `backend/tests/test_check_no_litellm.py::test_real_repo_is_clean` and `bash scripts/check_pg_major.sh` against a PG17 server (the CI step) pass.
