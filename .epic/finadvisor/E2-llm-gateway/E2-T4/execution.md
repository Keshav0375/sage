# E2-T4 execution

## Tests written

sha: 076e774d08dff6b49b95e79a6816ceb527b3b827

Gate tests are in `backend/tests/unit/test_coverage_gate.py` (criterion 1; the last two cover script guards).

| Test | Criterion | Failure seen |
|---|---|---|
| `test_combine_counts_both_jobs` | 1 | FileNotFoundError: `backend/scripts/coverage_gate.sh` missing |
| `test_total_below_limit_fails` | 1 | same |
| `test_uncovered_changed_lines_fail` | 1 | same |
| `test_missing_data_file_fails` | 1 (extra) | same |
| `test_changed_file_missing_from_report_fails` | 1 (extra) | same |
| `tests/ci/test_epic_flow.py::test_order_ends_with_e9` | 3 | `9 != 10` |
| `tests/ci/test_epic_flow.py::test_ticket_type_from_label` | 4 | AttributeError: `epic_flow` has no `ticket_type` |
| `tests/ci/test_ci_workflow.py::test_installs_come_from_lock_files` (tuple only) | 5 | `job backend-coverage not found` |

Fixture proof: with a temporary copy of the script and the `[tool.coverage]` config from plan.md, diff-cover 12.1.1
from a scratch venv and `COVERAGE_FILE` set on the outer run, the five gate tests gave 5 passed. Both were removed
before the commit. `ruff check` and `ruff format --check` are clean on the new file.

## Attempt 1

sha: 43ecc1eec2e94cd3f3938e615d611ad45cb63399

### Edits (plan 4 to 12)

- `backend/pyproject.toml`: `diff-cover = "12.1.1"`, `[tool.coverage.run]`, `[tool.coverage.report]` (`fail_under = 80`, `precision = 2`, `include_namespace_packages`).
- `backend/poetry.lock`: locked with Poetry 2.1.2; adds only `diff-cover` 12.1.1, `chardet` 7.8.0, `jinja2` 3.1.6 and the new content hash.
- `backend/scripts/coverage_gate.sh`: new, text as in the plan.
- `.github/scripts/epic_flow.py`: 525 in `ORDER`, `ticket_type`, `set_option`, two query fields, labels, the type loop at the end.
- `.github/workflows/ci-backend.yml`: coverage flags, two uploads, job `backend-coverage`, gate `needs`.
- `docs/ci.md`, `docs/repo-layout.md`: job rows and "Coverage limits".

### Commands (through `worktree.py run E2-T4`)

| Command | Result |
|---|---|
| A: `poetry lock` (2.1.2), `poetry export --with dev` | exit 0 |
| A: `pip-audit --strict` (2.10.1, the two CI ignores) | `No known vulnerabilities found, 3 ignored` |
| A: `poetry check --lock && poetry install --with dev` | exit 0, 3 installs |
| B: unit with coverage | `602 passed, 126 deselected` |
| B: `make test-integration` with coverage (slot integration) | `126 passed, 602 deselected` |
| B: `coverage_gate.sh origin/master` | exit 0, `TOTAL 1568 13 99.17%`; Diff Coverage: `No lines with coverage information in this diff.` |
| C: `pytest tests/unit/test_coverage_gate.py -v` | `5 passed` |
| C: `unittest discover -s tests/ci` | `Ran 69 tests`, `OK` |
| C: `ruff check`, `ruff format --check`, `mypy src/` | `All checks passed!`, `114 files already formatted`, `no issues found in 33 source files` |
| C: `make test-unit` | `602 passed, 126 deselected` |
| C: `model_lifecycle`, `fit_gate --check`, `check_gate_committed`, `check_no_litellm.sh` | exit 0 |
| `actionlint .github/workflows/ci-backend.yml` | exit 0 |

- The report of run B lists 33 files, the same number as `backend/src/**/*.py`.
- `epic_flow.py` was not run against the live board. A scratch script parsed every query it sends (graphql-core,
  installed in a scratch venv only; syntax, brace balance and nesting, no schema check) and ran `main()` with a
  stubbed `gql`: Spike and Story written, a set value kept, epics skipped, a missing option or field skipped.
- Compose stack of the integration slot removed; `docker ps` as before. Generated coverage files moved out of the
  worktree; the tree is clean.

### Findings fixed

None (first build).

### Decisions

- `coverage_gate.sh` is committed executable (100755), like the scripts in `scripts/`.
- Commit message is the one of plan step 12.

### Unverified until the PR's CI run

Linux and GitHub Actions behaviour, the artifact path after download, and the new GraphQL fields against GitHub.
