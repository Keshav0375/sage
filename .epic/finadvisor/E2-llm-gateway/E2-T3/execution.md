# E2-T3 execution

## Tests written

sha: b586774

Run: `python3 -m unittest discover -s tests/ci -p "test_*.py"` gives 66 tests, 33 failures (subtests counted), 0 errors.
`poetry run pytest tests/unit/test_import_rules.py tests/test_check_no_litellm.py` gives 1 failed, 6 passed.
`ruff check` and `ruff format --check` on `backend/` pass. No `.pyc` under `.github/`. `gh` was only ever a stub.

"Missing files" = `ci-backend.yml`, `ci-security.yml` and `ci-compose.yml` do not exist (assertion, not import error).

### tests/ci/test_ci_workflow.py (all 20 present names kept, 1 new)

| Test | Criterion | Present result |
|---|---|---|
| test_triggers_are_pull_request_and_push_to_main_and_master | 1 | FAIL, missing files (and weekly schedule) |
| test_top_level_permissions_are_read_only | 1 | FAIL, missing files |
| test_concurrency_cancels_superseded_pull_request_runs | 1 | FAIL, missing files |
| test_every_job_is_present | 1 | FAIL, job not found in the three files |
| test_every_job_has_a_timeout | 1 | FAIL, job not found |
| test_every_uses_is_pinned_to_a_full_sha_with_a_tag_comment | 1 | FAIL, no `uses` found |
| test_installs_come_from_lock_files | 1 | FAIL, job not found |
| test_static_job_runs_model_check_and_tooling (adds the import test command) | 1, 7 | FAIL, job not found |
| test_unit_job_excludes_integration | 1 | FAIL, job not found |
| test_integration_job_requires_services_and_checks_skips_and_major | 1 | FAIL, job not found |
| test_postgres_image_matches_compose_and_major_file | 1 | FAIL, no image in the three files |
| test_integration_password_expression_is_the_same_in_service_and_env | 1 | FAIL, job not found |
| test_security_jobs_fail_on_a_finding_and_scan_what_the_ticket_names | 1 | FAIL, job not found |
| test_compose_teardown_names_the_compose_file | 1 | FAIL, job not found |
| test_move_has_no_path_skip (new) | 8 | FAIL, job not found |
| test_removed_v2_jobs_stay_out | 1 | PASS: a negative rule; empty text today, real check once the files exist |
| test_no_secrets_context_and_no_gitleaks_ignore | 1 | PASS: same reason |
| test_eval_gate_workflow_is_gone | 1 | PASS: true on present code |
| test_no_dev_extra_anywhere_under_github | 1 | PASS: true on present code |
| test_gitleaks_config_extends_the_defaults | 1 | PASS: true on present code |
| test_trivy_ignore_entries_have_an_expiry_and_a_reason | 1 | PASS: true on present code |

### tests/ci/test_workflow_rules.py (new)

| Test | Criterion | Present result |
|---|---|---|
| test_gate_needs_all_jobs | 2 | FAIL, missing files (bad samples run first and are caught) |
| test_no_workflow_path_filter | 2 | FAIL, missing files (bad samples caught) |
| test_gate_results | 3 | FAIL, `.github/scripts/ci_gate.py` missing |
| test_changed_paths | 3 | FAIL, `ci_gate.py` missing |
| test_workflow_basics | 4 | FAIL, missing files (bad samples caught) |
| test_changes_job_name | 5 | FAIL, missing files (bad samples caught) |
| test_deploy_files_call_no_ingest_or_eval | 4 | PASS: no deploy file exists; the rule is proven on text samples |
| test_job_names_unique | 6 | PASS: present names are unique; the rule is proven on a bad sample |

### tests/ci/test_branch_rules.py (new, stub `gh`, PATH holds only the stub)

| Test | Criterion | Present result |
|---|---|---|
| test_payload_master | 9 | FAIL, `.github/scripts/branch_rules.py` missing |
| test_payload_main_has_no_ticket_title | 9 | FAIL, script missing |
| test_required_checks_are_job_ids | 9 | FAIL, script missing |
| test_unexpected_get_stops_before_any_put (2 subtests) | 9 (safety) | FAIL, script missing |

### backend/tests

| Test | Criterion | Present result |
|---|---|---|
| unit/test_import_rules.py::test_import_rules (new) | 7 | PASS: the code already keeps the borders; the rule lives in the test |
| unit/test_import_rules.py::test_bad_import_fails (new) | 7 | PASS: sample-only, proves the rule catches 5 bad imports |
| test_check_no_litellm.py::test_allowlisted_paths_pass (line 70 changed) | 10 | FAIL, script does not allowlist `ci-backend.yml` |
| test_check_no_litellm.py::test_real_repo_is_clean | 10 | PASS: existing |
| tests/ci/test_check_pg_major.py::RepoFilesTest::test_expected_major_file_holds_17 | 10 | PASS: existing, file not changed (plan keeps it) |

Not covered by a test here: `scripts/check_pg_major.sh` default path (CI step and plan command only).

## Attempt 1

sha: 4087419

### Edits (plan edits 6-17; 1-5 were in b586774)

- `.github/workflows/ci.yml` removed; new `ci-backend.yml` (with the import border step and `backend-gate`), `ci-security.yml` (weekly `0 6 * * 1`, `security-gate`), `ci-compose.yml` (`compose-gate`). Job blocks are slices of the old file.
- `.github/scripts/ci_gate.py`, `.github/scripts/branch_rules.py` (new, stdlib).
- `epic-flow.yml` checkout pinned; `pr-ticket.yml` concurrency group.
- `scripts/check_pg_major.sh`, `scripts/check_no_litellm.sh` point at `ci-backend.yml`.
- `docs/ci.md`, `docs/repo-layout.md`.
- No `changes` job, no `needs: changes`, no path skip (D1). No test edited, no dependency added.

### Commands

| Command (through `worktree.py run E2-T3`) | Result |
|---|---|
| `python3 -m unittest discover -s tests/ci -p "test_*.py"` | Ran 66 tests, OK |
| `pytest tests/unit/test_import_rules.py tests/test_check_no_litellm.py` | 7 passed |
| `ruff check .`, `ruff format --check .`, `mypy src/` (backend) | All checks passed; 109 files already formatted; no issues in 32 source files |
| `make test-unit` | 591 passed, 127 deselected |
| `make test-integration` (`--slot integration`) | 127 passed, 591 deselected, none skipped |
| `scripts/check_pg_major.sh`, default workflow path, real PG17 | ok, server_version_num=170010, image pgvector:0.8.5-pg17 |
| `model_lifecycle`, `fit_gate.py --check`, `check_gate_committed.py` | exit 0 |
| `scripts/check_no_litellm.sh` | exit 0 |
| `actionlint` | exit 0, no findings |
| `compare_jobs.py` | exit 0: unchanged: 7 jobs, 8 env values |
| `git grep -n 'ci\.yml'` | only `test_check_pg_major.py:41` and `test_ci_workflow.py:79` (both expected) |
| `git status --porcelain --ignored .github` | no `__pycache__` |

### Findings fixed

- `ruff format` / E501 on the two new scripts (CI does not lint `.github/scripts`; fixed anyway with the backend config).

### Decisions and open points

- None beyond the plan and research.
- `branch_rules.py` was never run against the live repo (tests use a stub `gh`). The owner command is in `docs/ci.md`, section "Gates and branch rules".
- Not run here: the `compose`, `pip-audit`, `gitleaks`, `trivy` jobs and the workflows on GitHub. The PR's first CI run must show `backend-gate`, `security-gate`, `compose-gate` green before the owner runs the script.
- For the executor (plan "Also touched"): add the owner command and the protection JSON to the PR body, and write `follow-ups/E2-T3-branch-rules-and-path-skip.md`. Not done in this stage.

## Attempt 2 (review fix: gate-guard-misses-job)

sha: 21e2ffb (21e2ffbaae4a4d30b5d691beb22f292bedbd8d21)

### Root cause

`jobs()` only took `^  <id>:` followed by nothing, so a job key with a trailing comment or in quotes joined the job above it. `test_branch_rules.py` had a second copy of the same regex.

### Edits (tests only; no workflow or script changed, no test weakened)

- `tests/ci/test_workflow_rules.py`: `jobs()` now takes every non-comment line at indent 2 as a job key (comment, quotes, anchor, one-line flow mapping) and strips the quotes. This is wider than the review's smallest fix, and a line that is not a job now fails the gate test instead of being skipped.
- Same file, `gate_problems`: rejects `continue-on-error` anywhere in a gated file (comments too), `||` in the gate job (covers `|| true`, `|| :`, `|| exit 0`), and any `if:` in the gate job besides `if: always()`.
- Same file, `test_gate_needs_all_jobs`: bad samples for a commented, double-quoted, single-quoted and flow-style job key missing from `needs`, and for `continue-on-error`, `|| true` and a step `if:`.
- `tests/ci/test_branch_rules.py`: uses the shared `jobs()`; its own regex and `import re` removed. The sibling import works under `unittest discover -s tests/ci`, which CI uses.

### Proof that the new samples fail with the old code

Scratch script (not committed): ran the new `test_gate_needs_all_jobs` with `jobs()` and `gate_problems()` swapped for those of `4087419:tests/ci/test_workflow_rules.py`.

- old `jobs` + old `gate_problems`: 7 subtests failed (4 job keys, `continue-on-error`, `|| true`, step `if`)
- old `jobs` + new `gate_problems`: 4 subtests failed (the 4 job keys)
- new code: 0 failed

### Commands

| Command (through `worktree.py run E2-T3`) | Result |
|---|---|
| `python3 -m unittest discover -s tests/ci -p "test_*.py"` | Ran 66 tests, OK |
| `pytest tests/unit/test_import_rules.py tests/test_check_no_litellm.py -q` | 7 passed |
| `ruff check .`, `ruff format --check .`, `mypy src/` (backend) | All checks passed; 109 files already formatted; no issues in 32 source files |
| `compare_jobs.py` | exit 0: unchanged: 7 jobs, 8 env values |
| `actionlint` | exit 0 |
| `git status --porcelain` | empty |

Not run again: `make test-unit`, `make test-integration` and the other plan commands of attempt 1; only two files under `tests/ci` changed since.

`ruff` with the backend config still reports three E501 lines in the two `tests/ci` files that this fix did not touch (no job lints `tests/ci`).

### Open points (unchanged from attempt 1)

- Nothing ran on GitHub yet; `branch_rules.py` never ran against the live repo.
- For the executor: owner command and protection JSON in the PR body, `follow-ups/E2-T3-branch-rules-and-path-skip.md`, and after the owner's run check that the three gates have `app_id` 15368 (review note on `branch_rules.py:54`, not changed here).
