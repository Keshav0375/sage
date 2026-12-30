# E2-T4 present coverage, and how coverage, pytest-cov and diff-cover behave in the planned gate

## Answer

### The number
Combined unit + integration line coverage of `backend/src` at 38894fe: **99.11%, 1568 statements, 14 missed** (first run of the same commit: 98.98%, 16 missed; only `retrieval/retriever.py` 150-153 varied). Above 80, so **`fail_under = 80`**.

| Run | Coverage | Statements | Missed | Tests |
|---|---|---|---|---|
| combined | 99.11% | 1568 | 14 | |
| unit only | 89.86% | 1568 | 159 | 596 passed, 1 failed, 0 skipped, 126 deselected |
| integration only | 74.04% | 1568 | 407 | 126 passed, 0 failed, 0 skipped, 597 deselected |

The one unit failure, `tests/test_service_gate.py::test_make_test_unit_deselects_integration`, comes from the measuring method (the `PYTEST=` override reaches the test's `make -n`); it passes without the override. CI calls pytest directly (`.github/workflows/ci-backend.yml:121`, `:239`), so CI does not hit it.

**Integration alone is below 80**, so both test jobs must pass `--cov-fail-under=0`.

### The four behaviour questions
- (a) Yes. pytest-cov 7.1.0 takes `fail_under` from `[tool.coverage.report]` with `--cov` alone (exit 1, also with `--cov-report=`). `--cov-fail-under=0` turns it off. Test failures still exit 1.
- (b) `COVERAGE_FILE=.coverage.unit` leaves exactly that file. Plain `coverage combine` merges and deletes all `.coverage.*`, and **exits 0 with one suite missing**. `coverage combine .coverage.unit .coverage.integration` exits 1 if either is missing. `coverage report` and `xml` also combine implicitly, so they accept one file alone.
- (c) The value is **rounded**. At precision 0, 79.5 to 79.999 exits 0 (79.6 passes, silent pass). With `precision = 2`, 79.6 fails (exit 2); 79.995 still passes. Fail-under exit code: `coverage report` 2, pytest-cov 1. No data: 1.
- (d) Subprocess code is **not** measured by default. `[run] patch = ["subprocess"]` measures children that inherit or copy the environment; not needed for the limit.

### diff-cover
`poetry add --group dev diff-cover` selects **12.1.1** (Apache-2.0) and writes `^12.1.1`. New packages: diff-cover 12.1.1, chardet 7.8.0 (0BSD), jinja2 3.1.6 (BSD). No other version or marker changes. With Poetry 2.1.2 (CI's version) and `diff-cover==12.1.1` the only other lock change is the content hash.

Cases that **exit 0 without checking anything** with the ticket's plain command:
1. run from the repo root on `backend/coverage.xml` (even uncovered code);
2. new file in a subpackage without `__init__.py`;
3. XML paths that match nothing (`<source>` or filenames differ, or `<source>` missing);
4. valid XML with no classes;
5. git `diff.relative=true`;
6. untracked new file (no `--include-untracked`);
7. HEAD equal to base.

Correct exit 0: docs only, comment only, tests only. Loud failures: unknown base, orphan, shallow clone, missing or empty XML. Staged and unstaged changes are included.

The smallest tested check that closes 1-5 is the script below. 6 and 7 stay; neither occurs in a clean PR checkout.

## Evidence
Full outputs are beside this file: `measure.md`, `behaviour.md`, `diffcover.md`, `gate-short.md`. Versions: coverage 7.17.4, pytest-cov 7.1.0, diff-cover 12.1.1, Python 3.12.16; pytest 9.0.3 for the measurement, 9.2.0 in the throwaway experiments.

### Measurement commands (cwd = worktree root)
- `S=/private/tmp/claude-501/s/498598513722/scratchpad/e2t4-cov/measure`
- `W = python3 -I /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T4`
- `E = env PYTHONDONTWRITEBYTECODE=1 POETRY_VIRTUALENVS_PATH=$S/venvs POETRY_VIRTUALENVS_IN_PROJECT=false`
- `P = poetry run pytest -rfEs --cov --cov-config=$S/coveragerc --cov-fail-under=0 --cov-report=`
- `$S/coveragerc`: `[run] source = src`, `relative_files = true`
1. `W -- E poetry -C backend install --with dev`
2. `W -- E make test-unit "PYTEST=env COVERAGE_FILE=$S/u/.coverage.unit P"`
3. `W --slot integration -- E make test-integration "PYTEST=env COVERAGE_FILE=$S/i/.coverage.integration P"`
4. in backend/: `poetry run coverage combine --rcfile=$S/coveragerc --data-file=$S/c/.coverage --keep $S/u/.coverage.unit $S/i/.coverage.integration`, then `poetry run coverage report --rcfile=$S/coveragerc --data-file=$S/c/.coverage --precision=2 -m` (and once per single data file).

`docker ps` showed the same 4 k8s containers before and after; `git status --short` of the worktree was empty (`measure.md`).

### Package source (installed versions)
- (a) `pytest_cov/plugin.py:270-271`: "if self.options.cov_fail_under is None and hasattr(cov_config, 'fail_under'):" then `self.options.cov_fail_under = cov_config.fail_under`.
- (b) `coverage/cmdline.py:869`: `self.coverage.combine(data_paths, strict=True, ...)`; `:886-887`: `self.coverage.load()` / `self.coverage.combine(strict=False, ...)` (implicit combine before every report; I read these lines).
- (c) `coverage/results.py:514`: `return round(total, _fail_under_precision(fail_under, precision)) < fail_under`; `pytest_cov/plugin.py:373` uses it for the exit code, `:413` compares unrounded for the message only, so it can print FAIL and exit 0.
- (d) pytest_cov 7.1.0 sets no subprocess environment (grep empty); `coverage/patch.py:114-118` sets `COVERAGE_PROCESS_CONFIG` only under `patch=subprocess`.
- diff-cover: `violationsreporters/violations_reporter.py` looks files up by exact path and skips non-matches; `report_generator.py:164` scores zero measured lines as 100; `diff_cover_tool.py:488-491` then returns 0; `git_diff.py:46-54` does not override `diff.relative`.
- `coverage/config.py:713`: `env_data_file = os.getenv("COVERAGE_FILE")`.

### coverage.xml with `source = ["src"]`, `relative_files = true`
`<source>src</source>`, filenames relative to src (`mod.py`, `sub/deep.py`). diff-cover matches them **only with cwd = backend/**.

### Gate script, tested end to end (bash 3.2.57, 60+ cases in `gate-short.md`)
```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
coverage combine .coverage.unit .coverage.integration
coverage report
coverage xml
[ -n "${1:-}" ] || exit 0
files=$(git diff --name-only --relative --diff-filter=d "$1...HEAD" -- 'src/*.py')
grep -qF '<source>src</source>' coverage.xml || { echo "coverage_gate: coverage.xml <source> is not src" >&2; exit 1; }
for f in $files; do
  grep -qF "filename=\"${f#src/}\"" coverage.xml || { echo "coverage_gate: $f is not in coverage.xml" >&2; exit 1; }
done
GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=diff.relative GIT_CONFIG_VALUE_0=false diff-cover coverage.xml --compare-branch="$1" --fail-under=90
```
Tested with:
```toml
[tool.coverage.run]
source = ["src"]
relative_files = true

[tool.coverage.report]
fail_under = 80
precision = 2
include_namespace_packages = true
```
Exits: covered, docs, comment, tests-only, empty file, deletion, rename 0; uncovered changed lines 1; total below 80 2; unknown or orphan base 128; a data file missing 1; rewritten XML 1.

`diffcover.md` part 3 holds a longer alternative (a second diff-cover run against the empty tree). It is not needed: coverage.xml lists every src file, empty ones too, so a filename check is enough.

## For the plan
- `backend/pyproject.toml`: the two tables above; `diff-cover = "12.1.1"` in the dev group. Lock with **Poetry 2.1.2** (2.5.1 rewrites unrelated constraint strings and the header). A plain `poetry add diff-cover` writes a caret, so give the version.
- `backend/scripts/coverage_gate.sh`: the script above. Call it with `poetry run` so `coverage` and `diff-cover` are on PATH. In CI the base is `origin/<base branch>` with `fetch-depth: 0` (a local `master` ref does not exist in a CI clone).
- Both test jobs: `--cov --cov-fail-under=0` (add `--cov-report=` to keep logs short), run from `backend/`; from another directory the config is not found and nothing is checked (exit 0).
- `backend/tests/unit/test_coverage_gate.py` traps:
  - It runs inside the `backend-unit` job, where `COVERAGE_FILE=.coverage.unit` is set. **Remove `COVERAGE_FILE` (and `COVERAGE_*`) from the child environment**, or the inner `combine` writes to the wrong data file (`config.py:713`; the nested case itself was not run).
  - Copy the script into `<tmp>/backend/scripts/`; it `cd`s relative to itself.
  - `test_uncovered_changed_lines_fail`: keep the total above 80 so that diff-cover is what fails; assert exit 1, "Missing lines", and no "No lines with coverage information".
  - `test_total_below_limit_fails`: exit code is 2.
  - Use real `pytest --cov` data, or data with the same relative paths.
- `.gitignore:24-27` already ignores `.coverage`, `.coverage.*` and `coverage.xml`.
- Data files are consumed by `combine`; a rerun of the gate needs the artifacts again.
- Do not add `omit` or `skip_empty` without changing the filename check: a changed file absent from coverage.xml fails the gate (closed, not silent).
- Code run only in subprocesses counts as missed (`scripts/` is outside `source` anyway). `src/entrypoint.py` is 98.44% combined from in-process tests, so no `patch` setting is needed for the limit. The list of subprocess tests is in `behaviour.md`.
- Put 99.11% (1568 statements, 14 missed; 98.98% on one run) in the PR.

## Decisions
- `fail_under = 80`: measured value is higher (ticket rule).
- Proposed additions beyond the ticket text, for the plan to record: `precision = 2` (else 79.5 passes an "80" limit), `include_namespace_packages = true` (else a package without `__init__.py` is invisible), the filename and `<source>` check, and naming both data files in `combine`.

## Unverified
- Nothing ran on Linux, bash 5 or GitHub Actions. The number is from local macOS; CI may differ slightly.
- The gate script was run in a temporary repo, not on the real FinAdvisor suite and pyproject.
- Branch coverage was not measured (the limit is lines).
- Gate limits: untracked files and HEAD equal to base pass; a changed src path with a space or non-ASCII character fails even when covered; a user's `diff.srcPrefix` or `diff.dstPrefix` makes diff-cover crash (exit 1).
- The nested-`COVERAGE_FILE` trap is read from source, not reproduced.
- "Worktree unchanged" rests on the helpers' `git status` output; I have no shell.
