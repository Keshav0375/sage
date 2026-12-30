# E2-T4 plan

Base: worktree `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T4` at 38894fe. Paths below are relative to it. Facts and proofs: `research.md` in this folder.

## Criteria

1. Coverage gate tests -> `backend/tests/unit/test_coverage_gate.py::test_combine_counts_both_jobs`, `::test_total_below_limit_fails`, `::test_uncovered_changed_lines_fail` (unit). Two more for script branches: `::test_missing_data_file_fails`, `::test_changed_file_missing_from_report_fails` (unit).
2. PR job log shows the combined total and the diff-cover result, and the PR states the measured value -> after merge: only the PR's CI run makes the `backend-coverage` log. It does not exist when the acceptance check runs.
   - Proven locally: `coverage_gate.sh origin/master` on the real data files prints `TOTAL` and the diff-cover report (Commands, block B). `docs/ci.md` in the diff and the commit message hold 99.11%.
   - Read from the PR's CI run (`gh pr checks <pr>`, then `gh run view --job <id> --log`): the `TOTAL` line and a `Diff Coverage` section. This PR changes no `backend/src/*.py`, so the expected diff-cover result is `No lines with coverage information in this diff.` A log without a `Diff Coverage` section means the base ref did not reach the script: that is a failure, although the job is green.
   - The PR body of ship.py is fixed; the value reaches the PR through `docs/ci.md` and the commit message.
3. ORDER has ten entries, 525 last -> `tests/ci/test_epic_flow.py::test_order_ends_with_e9` (unit).
4. Ticket type from label -> `tests/ci/test_epic_flow.py::test_ticket_type_from_label` (unit).
5. `backend-gate` needs `backend-coverage` -> `tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs` and `::test_workflow_basics` (unit, present, no edit). Both also pass without the new job, so `tests/ci/test_ci_workflow.py::test_installs_come_from_lock_files` gets `backend-coverage` in its job tuple (red until the job exists).

## Edits (in order)

### Tests (test-writer)

1. `backend/tests/unit/test_coverage_gate.py` (new). Criterion 1.
   - `from tests.spikes import IN_CHECKOUT, REPO_ROOT`; `pytestmark = pytest.mark.skipif(not IN_CHECKOUT or shutil.which("git") is None or shutil.which("bash") is None, reason=...)`. No `integration` marker (`backend/tests/test_service_gate.py` pins those counts).
   - Temp repo in `tmp_path/repo`: copy the real `backend/pyproject.toml` and `backend/scripts/coverage_gate.sh` to the same places; write `backend/src/__init__.py` (empty), `backend/src/mod.py`, and `backend/unit_driver.py` / `backend/integration_driver.py` (`from src import mod`, plus calls).
   - Data files: `[sys.executable, "-m", "coverage", "run", f"--data-file=.coverage.{suite}", f"{suite}_driver.py"]`, cwd `repo/backend`.
   - Gate: `["bash", "backend/scripts/coverage_gate.sh", *args]`, cwd `repo` (proves the script's own `cd`).
   - Every subprocess gets this `env`, never `os.environ` as a whole (the CI job sets `COVERAGE_FILE`, which would redirect the inner run): `{"PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}", "HOME": str(tmp_path), "GIT_CONFIG_NOSYSTEM": "1"}`. Do not `.resolve()` `sys.executable` (it would leave the venv).
   - Git: `git init -q`, commits with `-c user.email=t@t.invalid -c user.name=t -c commit.gpgsign=false`, base ref by `git update-ref refs/remotes/origin/master HEAD` (no network).
   - `test_combine_counts_both_jobs`: `mod.py` has `unit_path()` and `integration_path()`, 20 statements each; each driver calls one. First assert `coverage report --data-file=.coverage.<suite>` returns 2 for each (52% alone). Gate with no base: exit 0.
   - `test_total_below_limit_fails`: `mod.py` = 38 top-level assignments, then `def never():` with 10 assignments (39 of 49 = 79.59%); both drivers only import. Gate with no base: exit **2**, `79.59` in the output (fails if `precision = 2` is lost, because 79.59 rounds to 80).
   - `test_uncovered_changed_lines_fail`: base commit with 40 assignments; set the base ref; append `def added(x):` with 3 body lines, commit; run both drivers (import only). Gate `origin/master`: exit 1; the output has `93.18` (total passed), `Missing lines`, `src/mod.py`, and not `No lines with coverage information`.
   - `test_missing_data_file_fails`: only the unit driver runs; exit not 0, `.coverage.integration` in the output.
   - `test_changed_file_missing_from_report_fails`: in the copied pyproject add `omit = ["*/skipped.py"]` under `[tool.coverage.run]`; base commit; set the base ref; commit a new `backend/src/skipped.py`; run both drivers. Gate `origin/master`: exit 1, `src/skipped.py is not in coverage.xml`.
2. `tests/ci/test_epic_flow.py`: two test methods (stdlib only, no network). Criteria 3, 4.
   - `test_order_ends_with_e9`: `len(epic_flow.ORDER) == 10`, `epic_flow.ORDER[-1] == 525`.
   - `test_ticket_type_from_label`: `ticket_type(999, {"spike"}, None) == "Spike"`, same for `bug` -> `Bug` and `story` -> `Story`; `{"ticket"}` -> `"Story"`; `ticket_type(999, {"spike"}, "Story") is None`; `ticket_type(525, {"epic"}, None) is None`.
3. `tests/ci/test_ci_workflow.py:97`: add `"backend-coverage"` to the tuple in `test_installs_come_from_lock_files`. Never add it to `MOVED_JOBS` (`test_move_has_no_path_skip` forbids `needs:` there). Criterion 5.

### Dependency and config

4. `backend/pyproject.toml`: after `moto` in the dev group add `diff-cover = "12.1.1"` (exact, no `^`), and add:

```toml
[tool.coverage.run]
source = ["src"]
relative_files = true

[tool.coverage.report]
# Lines of unit and integration together (ASSUMPTION, arch 14.3); the limit only goes up.
fail_under = 80
precision = 2
include_namespace_packages = true
```

5. `backend/poetry.lock`: lock with **Poetry 2.1.2** (Commands, block A), not the machine's 2.5.1. The lock diff may hold only `diff-cover` 12.1.1, `chardet` 7.8.0, `jinja2` 3.1.6 and the content hash. Any other change: stop and report. Then `cd backend && poetry install --with dev --no-interaction`. Criterion 1.

### Logic

6. `backend/scripts/coverage_gate.sh` (new), exactly this (research Decision 4: no `GIT_CONFIG_*` line). Criteria 1, 2.

```bash
#!/usr/bin/env bash
# Usage: coverage_gate.sh [base-ref]. Total limit: pyproject.toml. Changed lines: 90 (ASSUMPTION).
set -euo pipefail
cd "$(dirname "$0")/.."
coverage combine .coverage.unit .coverage.integration
coverage report
coverage xml
[ -n "${1:-}" ] || exit 0
files=$(git diff --name-only --relative --diff-filter=d "$1...HEAD" -- 'src/*.py')
# diff-cover passes a file it cannot find in the report, so check that first.
grep -qF '<source>src</source>' coverage.xml || { echo "coverage_gate: coverage.xml <source> is not src" >&2; exit 1; }
for f in $files; do
  grep -qF "filename=\"${f#src/}\"" coverage.xml || { echo "coverage_gate: $f is not in coverage.xml" >&2; exit 1; }
done
diff-cover coverage.xml --compare-branch="$1" --fail-under=90
```

7. `.github/scripts/epic_flow.py`. Criteria 3, 4.
   - `:19-20`: append `525` to `ORDER`; comment `# E0 to E9`.
   - Module docstring, one line: `An empty "Ticket type" of a ticket (not an epic) is set from its label spike, bug or story (none: Story).`
   - `load()` meta query: add `types: field(name:"Ticket type"){... on ProjectV2SingleSelectField{id options{id name}}}`. Items query: `labels(first:20){nodes{name}}` inside `... on Issue{...}`, and `type: fieldValueByName(name:"Ticket type"){... on ProjectV2ItemFieldSingleSelectValue{name}}` beside the Status value.
   - New pure function after `ticket_moves`:

```python
def ticket_type(num, labels, current):
    """`Ticket type` to write, or None: epics get none and a set value stays."""
    if num in ORDER or current:
        return None
    return next((t for t in ("Spike", "Bug", "Story") if t.lower() in labels), "Story")
```

   - Move the mutation of `set_status` (`:104-105`) into one module function `set_option(item_id, field_id, option_id)`; `set_status` calls it.
   - At the **end** of `main()`, after the view update:

```python
    types = meta["types"] or {}
    type_opt = {o["name"]: o["id"] for o in types.get("options", [])}
    for num, item in by_num.items():
        labels = {lab["name"] for lab in item["content"]["labels"]["nodes"]}
        want = ticket_type(num, labels, (item["type"] or {}).get("name"))
        if not want:
            continue
        if want not in type_opt:
            print(f"#{num}: no Ticket type option {want}, skipped")
            continue
        set_option(item["id"], types["id"], type_opt[want])
        print(f"#{num}: Ticket type -> {want}")
```

### Wiring

8. `.github/workflows/ci-backend.yml`. Criteria 2, 5.
   - `backend-unit` run line (`:121`): `COVERAGE_FILE=.coverage.unit poetry run pytest -m "not integration" -v --tb=short --cov --cov-fail-under=0 --cov-report=`
   - `backend-integration` pytest line (`:239`): `COVERAGE_FILE=.coverage.integration poetry run pytest -m integration -v --tb=short -rs --cov --cov-fail-under=0 --cov-report= | tee "$RUNNER_TEMP/pytest-integration.log"`. `set -o pipefail` stays. No flag between `pytest` and `-m`; `COVERAGE_FILE` only on this command.
   - Last step of each test job (in integration after "No skipped integration tests"):

```yaml
      - name: Upload coverage data
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: coverage-unit
          path: backend/.coverage.unit
          include-hidden-files: true
          if-no-files-found: error
          overwrite: true
```
     Integration: `name: coverage-integration`, `path: backend/.coverage.integration`.
   - New job before `backend-gate`; the key line has **no trailing comment**; no `if:`, no `changes` (D2). Setup Python to install are the same four steps as in `backend-unit`:

```yaml
  backend-coverage:
    # Unit and integration data together: 80% of all lines, and on a pull request 90% of the
    # changed lines (both ASSUMPTION, arch 14.3; the limits only go up).
    needs: [backend-unit, backend-integration]
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    defaults:
      run:
        working-directory: backend

    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
        with:
          fetch-depth: 0

      - name: Setup Python
        uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0
        with:
          python-version: ${{ env.PYTHON_VERSION }}

      - name: Install Poetry
        run: pip install "poetry==${POETRY_VERSION}"

      - name: Check lock file matches pyproject.toml
        run: poetry check --lock

      - name: Install dependencies from backend/poetry.lock
        run: poetry install --with dev --no-interaction

      - name: Download coverage data
        uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          pattern: coverage-*
          merge-multiple: true
          path: backend

      - name: Coverage gate
        env:
          BASE_REF: ${{ github.base_ref }}
        run: poetry run bash scripts/coverage_gate.sh ${BASE_REF:+"origin/$BASE_REF"}
```
   - `backend-gate` (`:247`), one line: `needs: [backend-static, backend-unit, backend-integration, backend-coverage]`.

### Docs

9. `docs/ci.md`. Criterion 2.
   - Row `backend-unit`: add "with coverage; uploads `.coverage.unit`". Row `backend-integration`: add "records coverage and uploads `.coverage.integration`".
   - New row after it: `backend-coverage` | `ci-backend` | needs both test jobs, downloads both data files, `backend/scripts/coverage_gate.sh`: `coverage combine`, `coverage report`, `coverage xml`, and on a pull request `diff-cover` against the base branch.
   - New section `## Coverage limits` before `## Security jobs`: 80% of all lines, unit and integration together (`fail_under`, `backend/pyproject.toml`), and 90% of changed lines in a pull request (`coverage_gate.sh`); both ASSUMPTION (arch 14.3); they only go up; measured 99.11% (1568 statements, 14 missed, commit 38894fe, run on macOS) before the limit was set. The gate also fails when a data file or a changed `src` file is missing from the report.
10. `docs/repo-layout.md`: line 18, add `backend/scripts/coverage_gate.sh` to the path column and "coverage limits: 80% of lines, 90% of changed lines" to the text. Line 21, add "sets an empty `Ticket type` from the ticket's label". Criterion 2.

### Editor checks and commit

11. Run Commands blocks A, B and C. Block B is the run of `coverage_gate.sh` on the real data files with the real pyproject. If the total is below 80, or pip-audit reports `diff-cover`, `chardet` or `jinja2`, stop and report: never lower a limit and never add an ignore.
12. Commit:

```
[Fin-E2T04] Add the coverage gate and E9 to the epic order

Combined line coverage measured 99.11% (1568 statements, 14 missed) on 38894fe before the
limit was set. Limits: 80% of all lines (ASSUMPTION), 90% of changed lines (ASSUMPTION).
E9 (#525) is the last entry of ORDER.
```
No commit, PR title or PR body text may put `Refs`, `Closes`, `Fixes` or `Resolves` before `#525`: `pr_targets` would treat the epic as the started ticket.

## Also touched

Change in the same commit (pins):

| Change | Must move with it |
| --- | --- |
| `backend/pyproject.toml` | `backend/poetry.lock` (`poetry check --lock` in the CI jobs and `backend/Dockerfile:26,39`) |
| new job `backend-coverage` | `backend-gate` `needs` (`test_workflow_rules.py:90-93`), `docs/ci.md`, tuple at `test_ci_workflow.py:97` |
| new job and artifact actions | `timeout-minutes`, SHA pins with `# vX.Y.Z` (`test_workflow_rules.py:123-128`, `test_ci_workflow.py`) |
| `ORDER` | its comment, `test_order_ends_with_e9` |
| new script, new `epic_flow` behaviour | `docs/repo-layout.md` |

Keep as they are: pytest strings and order in the integration job (`test_ci_workflow.py:127,131-144`); no comment with `pytest -m integration` above the migrate step; the text `continue-on-error` nowhere in the workflow (`test_workflow_rules.py:84`); no `changes` job or `needs.changes` (`test_ci_workflow.py:207-209`).

No change: `.github/scripts/branch_rules.py` (no new required check), `ci_gate.py`, `ci-security.yml` (it audits the new packages by itself), `.gitignore` (already ignores the coverage files), `backend/Dockerfile`, settings, env files, compose.

## Commands to prove it

`W` = `python3 -I /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T4`. Exit 3 `PENDING` means: run the same command again. `S` = the session scratchpad.

A. Lock and audit (`ci-security.yml:54,63` on the new lock):
```
/Users/keshav/.local/bin/python3.12 -m venv S/audit
S/audit/bin/pip install "poetry==2.1.2" "poetry-plugin-export==1.10.2" "pip-audit==2.10.1"
W -- sh -c 'cd backend && S/audit/bin/poetry lock'
W -- sh -c 'cd backend && S/audit/bin/poetry export --with dev --without-hashes -f requirements.txt -o S/backend-requirements.txt'
W -- S/audit/bin/pip-audit -r S/backend-requirements.txt --strict --ignore-vuln PYSEC-2026-1325 --ignore-vuln PYSEC-2026-4298
W -- sh -c 'cd backend && poetry check --lock && poetry install --with dev --no-interaction'
git -C <worktree> diff backend/poetry.lock
```

B. The gate on the real data files (after all edits; the unit and integration runs are the CI flags):
```
W -- sh -c 'cd backend && COVERAGE_FILE=.coverage.unit poetry run pytest -m "not integration" -q --cov --cov-fail-under=0 --cov-report='
W --slot integration -- make test-integration "PYTEST=env COVERAGE_FILE=.coverage.integration poetry run pytest -rs --cov --cov-fail-under=0 --cov-report="
W -- sh -c 'cd backend && poetry run bash scripts/coverage_gate.sh origin/master'
```
Expected: exit 0, `TOTAL` about 99.11% (98.98% seen once), then `No lines with coverage information in this diff.` The data files are used up by the run; a second gate run needs both suites again. Do not set the `PYTEST=` override for the unit run: `test_service_gate.py::test_make_test_unit_deselects_integration` would fail.

C. Tests and static checks:
```
W -- sh -c 'cd backend && poetry run pytest tests/unit/test_coverage_gate.py -v'
W -- python3 -m unittest discover -s tests/ci -p 'test_*.py'
W -- sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'
W -- make test-unit
W -- sh -c 'set -a && . ./.env.integration && set +a && cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'
W -- bash scripts/check_no_litellm.sh
W -- git status --short
```
Integration tests are run by block B (`make test-integration` with coverage flags).

## Out of scope

- The `changes` job and path skip (D2), branch rules, making `backend-gate` required, the workflow split.
- Frontend coverage (E3-T1). New integration tests.
- Raising `fail_under` above 80.
- `epic_flow.py` on `main`: follow-up `follow-ups/E2-T4-epic-flow-on-main.md`.

## Decisions

- Research Decisions 1-12 apply. D2 wins over ticket line 26.
- `fail_under = 80` and 90% of changed lines are ASSUMPTION and are never lowered. Measured before: 99.11%.
- Two tests beyond the ticket (`test_missing_data_file_fails`, `test_changed_file_missing_from_report_fails`): each covers a guard of the script against a silent pass. The second is not in the research test table.
- `test_total_below_limit_fails` uses 79.59% so that it also pins `precision = 2`.
- `timeout-minutes: 10` for the new job, as for `backend-unit`.
- Open until the PR's CI run: Linux/Actions behaviour, the artifact path after download (a wrong path fails `combine`), the new GraphQL fields. `epic-flow` runs the PR's own `epic_flow.py` against the live board when the PR opens; a wrong query ends before any write.
