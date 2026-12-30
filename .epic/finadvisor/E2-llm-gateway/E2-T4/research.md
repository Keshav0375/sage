# E2-T4 research: coverage gate and E9 in the epic order

Paths are relative to the worktree `context/.runtime/sde/worktrees/E2-T4` (master 38894fe) unless they start with `context/` or `.epic/`. Parts: `research/coverage-behaviour.md`, `research/ci-and-pins.md`, `research/epic-flow.md` (each links its raw output).

Main result: combined line coverage today is **99.11%** (1568 statements, 14 missed), so `fail_under = 80`. The ticket's plain commands would let some bad PRs pass in silence; the script below closes that.

## Criteria

1. `backend/tests/unit/test_coverage_gate.py`: `test_combine_counts_both_jobs`, `test_total_below_limit_fails`, `test_uncovered_changed_lines_fail`. New script and test; nothing exists today.
2. The PR's `backend-coverage` log shows the combined total and the diff-cover result, and the PR states the value measured before the limit was set. Measured, see "Measured value".
3. `tests/ci/test_epic_flow.py::test_order_ends_with_e9`: ten entries, 525 last. `ORDER` has nine today (`.github/scripts/epic_flow.py:20`).
4. `tests/ci/test_epic_flow.py::test_ticket_type_from_label`. The script does not know the field today.
5. `test_gate_needs_all_jobs` and `test_workflow_basics` pass with the new job. They fail if the gate does not list it (`tests/ci/test_workflow_rules.py:90-93`).

## Measured value

Unchanged worktree at 38894fe, macOS, Python 3.12.16, coverage 7.17.4, pytest-cov 7.1.0 (`research/measure.md`):

| Run | Line coverage | Statements | Missed | Tests |
|---|---|---|---|---|
| combined | **99.11%** (an earlier run of the same commit: 98.98%, 16 missed) | 1568 | 14 | |
| unit only | 89.86% | 1568 | 159 | 596 passed, 1 failed, 126 deselected |
| integration only | **74.04%** | 1568 | 407 | 126 passed, 0 skipped |

- The one unit failure, `tests/test_service_gate.py::test_make_test_unit_deselects_integration`, comes from the `PYTEST=` override used to measure (it reads `make -n`). It passes without the override. CI calls pytest directly (`ci-backend.yml:121`, `:239`).
- The two totals differ only in `src/retrieval/retriever.py:152-153`.
- Commands, cwd = worktree root. `S` = a directory outside the repo; `S/coveragerc` holds `[run]`, `source = src`, `relative_files = true`; `W` = `python3 -I /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T4`; `P` = `poetry run pytest -rfEs --cov --cov-config=$S/coveragerc --cov-fail-under=0 --cov-report=`:
  1. `W -- make test-unit "PYTEST=env COVERAGE_FILE=$S/u/.coverage.unit P"`
  2. `W --slot integration -- make test-integration "PYTEST=env COVERAGE_FILE=$S/i/.coverage.integration P"`
  3. in `backend/`: `poetry run coverage combine --rcfile=$S/coveragerc --data-file=$S/c/.coverage --keep $S/u/.coverage.unit $S/i/.coverage.integration`, then `poetry run coverage report --rcfile=$S/coveragerc --data-file=$S/c/.coverage --precision=2 -m`
- After it: the compose stack was removed, `docker ps` as before, worktree `git status --short` empty.

## Code today

**CI.** `.github/workflows/ci-backend.yml`: jobs `backend-static` (24), `backend-unit` (92; pytest at 121), `backend-integration` (123; pytest with `tee` and `pipefail` at 237-239, skip check at 241-243), `backend-gate` (245; `needs: [backend-static, backend-unit, backend-integration]` at 247). No `changes` job. No artifact action is used in the repo.

**When `backend-unit` fails:** `backend-coverage` is skipped (GitHub: "If a job fails or is skipped, all jobs that need it are skipped"). `ci_gate.py` allows a skip only with a `changes` job that said `run=false` (`.github/scripts/ci_gate.py:54-60`), so the gate prints both jobs and exits 1. No edit.

**Dependencies.** `backend/pyproject.toml:32-40` dev group with `pytest-cov = "7.1.0"`; no `[tool.coverage]`. `.gitignore:24-27` already ignores `.coverage`, `.coverage.*`, `coverage.xml`. Each package under `backend/src` has `__init__.py`.

**`epic_flow.py` on a pull request event.** `epic-flow.yml:7-10` starts on opened, reopened, edited, closed for PRs into `master` (not on later pushes) and runs the PR's own copy of the script with `PROJECT_TOKEN` (`:25-30`). So the new code writes to the live board when the PR opens, before review by merge. Steps of `main()`:

1. Reads (`load`, 34-46). A failed query ends the run before any write (29-30).
2. Items with no Status get Ready or Closed (109-111).
3. The PR's ticket goes to In progress, or to Dev complete when merged; never backwards; nothing for an unmerged close (54-69, 119-124).
4. Epics: done to Closed, the first not done to In progress, a later one that is In progress to Ready (131-138).
5. Exactly one ticket stays In progress: `started` wins, the others go to Ready; if there is none, the first Ready ticket in the epic's sub-issue order starts (72-88, 140-147).
6. The "Ticket board" view filter is rewritten each time (149-152).

**Live board, read-only, 2026-12-30** (`research/epic-flow-board-raw.md`):

- #525 is "[E9] End-to-end demo", open, on the project, Status Ready. So `status[525]` (line 137) and `by_num[525]` (line 105) raise no KeyError.
- `Ticket type` exists: single select, options `Spike`, `Story`, `Bug`.
- 161 items = 10 epics (`ORDER` + 525) and 151 tickets. No ticket is without a parent. Only #377 (closed, no type label) has an empty type; none has two type labels.
- E2's open spikes come first in its sub-issue order. The start order of the ticket text is the present behaviour; no code change.

**Writes of the first run on this PR:** #514 to In progress, #374 (E2-T2) to Ready if it is still In progress, `Ticket type` = Story on #377, plus the view filter. The Status moves happen today too. About 8 `gh` calls, about 10 s (ESTIMATE; limit 5 min). `edited` writes nothing new. On merge: #514 to Dev complete, and the first Ready ticket starts.

**Effect of 525 in `ORDER`:** #525 is a ticket today (line 145) and becomes an epic. No write today.

## Arch rules

- 14.3 (`context/finadvisor/arch/deep-dive/14-delivery-workflows.md#143-pr-ci-d17`): `backend-coverage` "(80% of lines, unit and integration together; 90% of changed lines; ASSUMPTION; the limits never go down)", gate `backend-gate`. Both limits stay marked ASSUMPTION.
- 14.3.1 rule 3: gate with `if: always()` and all jobs in `needs`. Rule 5: "In PR 1 the moved jobs have no `needs: changes` and always run"; the path skip comes after the gates are required.
- 14.3.1 rule 7: read-only permissions, `timeout-minutes` per job, actions pinned by SHA.
- 14.5a, PR CI row: "all gates green", "blocks merge".
- D2 in `.epic/finadvisor/E2-llm-gateway/decision.md:8` wins over ticket line 26: no `changes` job, no `needs: changes`, no `if:`.

## Library facts

| Fact | Version, source |
|---|---|
| pytest-cov takes `fail_under` from the coverage config, so with `[tool.coverage.report] fail_under = 80` the integration job alone (74.04%) would fail. `--cov-fail-under=0` turns it off; test failures still fail | pytest-cov 7.1.0, `plugin.py:270-271`, and an experiment |
| `COVERAGE_FILE=.coverage.unit` leaves exactly that file | experiment |
| `coverage combine` without names exits 0 when one suite is missing. With both names it exits 1. It deletes its inputs unless `--keep` | coverage 7.17.4, `cmdline.py:869`, experiment |
| `fail_under` compares the **rounded** total: 79.6 passes a limit of 80 at the default precision 0. With `precision = 2` it fails. Exit code 2 | `results.py:514`, experiment |
| A new file in a folder without `__init__.py` that no test imports is not reported, unless `[report] include_namespace_packages = true` | experiment |
| Code run only in a child process is not measured. Not needed for the limit | `patch.py:114-118` |
| diff-cover exits 0 with "No lines with coverage information in this diff." when it finds no line, for any reason: an unmatched path scores 100 | diff-cover 12.1.1, `report_generator.py:164`, `diff_cover_tool.py:488-491` |
| Uncovered changed lines below the limit: exit 1 and "Missing lines". Unknown base, no merge base, shallow clone, missing or empty XML: non-zero | experiment |
| diff-cover **12.1.1** (Apache-2.0) is what `poetry add` selects; new packages chardet 7.8.0 and jinja2 3.1.6. No other version changes. `poetry add` writes `^12.1.1`: give the exact version | scratch copy of the lock, Poetry 2.1.2 |
| actions/upload-artifact v7.0.2 `cf430e030ddbb5b0abf93d22962f4752f3646cd9`; actions/download-artifact v8.0.2 `9000827ccba6bdab643e8b6fd33ac0654aef8333` | `git ls-remote --tags`, 2026-12-30 |
| Upload: `include-hidden-files` default false, `if-no-files-found` default warn, `overwrite` default false. Download: `merge-multiple` default false, `path` default the workspace. `defaults.run.working-directory` does not apply to `uses` steps | the actions' README and `action.yml` at these tags |
| checkout v4.2.2 on a pull request: HEAD is the merge commit; with `fetch-depth: 0` `origin/<base>` exists. `github.base_ref` is empty on a push | GitHub docs, `ref-helper.ts` |

**How the paths match.** With `source = ["src"]` and `relative_files = true`, run in `backend/`, coverage.xml has `<source>src</source>` and filenames relative to `src` (`mod.py`). diff-cover joins them to its working directory and compares with `backend/src/mod.py` from git. So pytest, coverage and diff-cover must all run in `backend/`. From the repo root diff-cover matches nothing and exits 0.

## Files to change

1. `backend/pyproject.toml`: `diff-cover = "12.1.1"` in the dev group, and

```toml
[tool.coverage.run]
source = ["src"]
relative_files = true

[tool.coverage.report]
fail_under = 80
precision = 2
include_namespace_packages = true
```

2. `backend/poetry.lock`: lock with **Poetry 2.1.2** (`ci-backend.yml:21`); 2.5.1 rewrites unrelated lines.
3. `backend/scripts/coverage_gate.sh` (new). Tested in a temporary repo, about 60 cases (`research/gate-short.md`):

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
diff-cover coverage.xml --compare-branch="$1" --fail-under=90
```

   The tested version also set `diff.relative=false` for diff-cover through `GIT_CONFIG_*`. That guards only a developer's own git setting, never CI; see Decision 4.
4. `.github/workflows/ci-backend.yml`:
   - Unit: `COVERAGE_FILE=.coverage.unit poetry run pytest -m "not integration" -v --tb=short --cov --cov-fail-under=0 --cov-report=`. Integration: the same flags after `pytest -m integration -v --tb=short -rs`, `COVERAGE_FILE=.coverage.integration`; `pipefail`, `tee` and the skip check stay. Do not put a flag between `pytest` and `-m` (`test_ci_workflow.py:127,136`). Set `COVERAGE_FILE` on the pytest command or step only.
   - Upload step in each: `path: backend/.coverage.unit` (or `.integration`), names `coverage-unit` and `coverage-integration`, `include-hidden-files: true`, `if-no-files-found: error`, `overwrite: true`.
   - Job key `  backend-coverage:` with **no trailing comment**; `needs: [backend-unit, backend-integration]`; no `if:`; `timeout-minutes`; `working-directory: backend`; checkout with `fetch-depth: 0`; Python, Poetry, `poetry check --lock` and `poetry install --with dev --no-interaction` as in the other jobs; download with `pattern: coverage-*`, `merge-multiple: true`, `path: backend`; then

```yaml
        env:
          BASE_REF: ${{ github.base_ref }}
        run: poetry run bash scripts/coverage_gate.sh ${BASE_REF:+"origin/$BASE_REF"}
```

   - `backend-gate`: `needs: [backend-static, backend-unit, backend-integration, backend-coverage]` on one line.
5. `backend/tests/unit/test_coverage_gate.py` (new).
6. `.github/scripts/epic_flow.py`:
   - `:20` append `525`, comment `# E0 to E9`; one docstring line about Ticket type.
   - `load()` meta query (35-36): `types: field(name:"Ticket type"){... on ProjectV2SingleSelectField{id options{id name}}}`. Items query (39-40): `labels(first:20){nodes{name}}` inside `... on Issue`, and `type: fieldValueByName(name:"Ticket type"){... on ProjectV2ItemFieldSingleSelectValue{name}}` beside the Status value.
   - Pure function, tested without network:

```python
def ticket_type(num, labels, current):
    """`Ticket type` to write, or None: epics get none and a set value stays."""
    if num in ORDER or current:
        return None
    return next((t for t in ("Spike", "Bug", "Story") if t.lower() in labels), "Story")
```

   - A loop at the **end** of `main()`, after the view update, writes it with the same mutation as `set_status` (104-105; share one small helper). A missing field or option: print the issue number and skip.
7. `tests/ci/test_epic_flow.py`: two tests.
8. `docs/ci.md`: rows 19 and 20 (coverage flags, artifact), a new `backend-coverage` row, and the limits: 80% of all lines and 90% of changed lines, both ASSUMPTION, they only go up, and the measured 99.11%.
9. `docs/repo-layout.md`: line 18 (coverage limits and `backend/scripts/coverage_gate.sh`), line 21 ("sets an empty Ticket type").

## Tests

| Criterion | Test | Notes |
|---|---|---|
| 1 | `test_combine_counts_both_jobs` | two data files, each below 80 alone, together pass: exit 0 |
| 1 | `test_total_below_limit_fails` | exit code **2** from `coverage report` |
| 1 | `test_uncovered_changed_lines_fail` | keep the total above 80, so that diff-cover is what fails: exit 1, "Missing lines" in the output, and no "No lines with coverage information" |
| 1 (extra, small) | one data file missing: exit not 0 | guards the named `combine` |
| 2 | the PR's `backend-coverage` job log; `docs/ci.md` in the PR diff | see Decision 6 |
| 3, 4 | `test_order_ends_with_e9`; `test_ticket_type_from_label` | `ticket_type(999, {"spike"}, None)` is Spike, the same for bug and story, `{"ticket"}` is Story, `ticket_type(999, {"spike"}, "Story")` is None, `ticket_type(525, {"epic"}, None)` is None |
| 5 | present `test_workflow_rules.py` and `test_ci_workflow.py` | no edit needed. Useful: add `"backend-coverage"` to the tuple at `test_ci_workflow.py:97`. Never to `MOVED_JOBS` (31-39): `test_move_has_no_path_skip` forbids `needs:` there |

Rules for `test_coverage_gate.py`:

- Temporary repo with `backend/src`, the **real** `backend/pyproject.toml` and the real script copied to `backend/scripts/` (the script changes to its own parent folder). Base ref without network: `git update-ref refs/remotes/origin/master HEAD`, as in `tests/ci/test_workflow_rules.py:276-280`; git identity by `-c` flags (250-255).
- Run it with an explicit small `env`, never `os.environ`: the job's `COVERAGE_FILE=.coverage.unit` would redirect the inner `combine`. Put `Path(sys.executable).parent` first on `PATH`, so that `coverage` and `diff-cover` are found without Poetry.
- `pytestmark = pytest.mark.skipif(not IN_CHECKOUT, ...)` from `backend/tests/spikes/__init__.py:5`: the dev image has no `scripts/`. Closest pattern: `backend/tests/test_check_no_litellm.py:12-48`.
- No `integration` marker: `backend/tests/test_service_gate.py:56,286-301` pins the integration counts.

Commands: `make test-unit`; `python3 -m unittest discover -s tests/ci -p 'test_*.py'`; in `backend/` `poetry check --lock`, `ruff check .`, `ruff format --check .`; `bash scripts/check_no_litellm.sh` (reads the lock).

### Every pin of the jobs, dev dependencies and scripts

| Pin | Result |
|---|---|
| `tests/ci/test_workflow_rules.py:90-93,123-128` | needs the gate's one-line `needs`, `timeout-minutes`, SHA pins with `# vX.Y.Z` |
| `tests/ci/test_ci_workflow.py:46,207-209` | job key without a comment; no `changes`, no `needs.changes` |
| `tests/ci/test_ci_workflow.py:127,131-144` | pytest strings and their order stay; no comment with `pytest -m integration` above the migrate step |
| `tests/ci/test_workflow_rules.py:84` | the text `continue-on-error` may not appear in the file, not even in a comment |
| `tests/ci/test_ci_workflow.py:96` | no `poetry install --no-root` |
| `.github/scripts/branch_rules.py:17`, `tests/ci/test_branch_rules.py` | no change: no new required check |
| `ci-backend.yml:54-55`, `backend/Dockerfile:26,39` (`poetry check --lock`) | lock and pyproject change together |
| `ci-security.yml:54,63` (`poetry export --with dev`, `pip-audit --strict`) | also audits diff-cover, chardet, jinja2 |
| `backend/Dockerfile:27,40,50-54` | runtime image unchanged; the dev image gets diff-cover and has no `scripts/` |
| `docs/ci.md:19-20`, `docs/repo-layout.md:18,20-21` | edits above. No list of `backend/scripts` or `backend/tests/unit` files is pinned |

## Same-file risk

- `ci-backend.yml`, `backend/pyproject.toml`, `backend/poetry.lock`: E2-T6 and E2-T11 (`epico.md:58-60`). E2-T10 is already on this base.
- `docs/ci.md`, `docs/repo-layout.md`: E2-T5, small separate edits, may run together (`epico.md:78`).
- After the merge each open backend PR must meet the 90% limit for changed lines, and the changed file check.

## Decisions

1. **`fail_under = 80`.** Measured 99.11% (98.98% in another run) is above it; the ticket lowers the limit only for a lower value. Raising it now is not asked.
2. **`--cov-fail-under=0` in both test jobs.** Integration alone is 74.04%. The total is judged once, in `backend-coverage`.
3. **Four small additions to the ticket text,** each for a proven silent pass: both data files named in `combine`, `precision = 2`, `include_namespace_packages = true`, and the check that `<source>` is `src` and that each changed `src/*.py` is in coverage.xml. A check on the text "No lines" was rejected: it would fail PRs that change only docs, comments or tests.
4. **No `GIT_CONFIG_*` line in the script.** It only helps a developer who set `diff.relative=true`; CI has no such setting. The build may keep the tested line; both are correct.
5. **No `changes` job, no `if:`** (D2). `backend-gate` is not required today.
6. **Where the PR states the measured value.** ship.py writes a fixed PR body (`factory/sde/templates/pr_body.md`) with no place for it, so the value goes into `docs/ci.md`, which is in the PR diff, and into the commit message. If the executor also adds it to the PR text, the `edited` event only runs epic-flow again.
7. **Epic or ticket: `num in ORDER`,** the rule already at line 145. It matches the board exactly; no second rule by label or parent.
8. **Set value stays:** `ticket_type` returns None for any value, also one that differs from the label, so no write is sent. Two type labels: Spike, then Bug, then Story.
9. **Missing option or field: skip and print, and do the type loop last.** A field for display must not stop the Status moves. #377 gets Story, as the ticket says for "no such label".
10. **PR title, body and commit text must not contain `Refs #525` or `Closes #525`.** `pr_targets` (49, 67) would treat #525 as the started ticket, move E2-T2 to Ready and write to #525. `E9 (#525)` is safe.
11. **Artifact names with `overwrite: true`,** so a re-run of a job can upload again.
12. **Follow-up, not in this ticket:** `issues` events run the copy of `epic_flow.py` on `main`, which keeps nine entries after this merge into `master`. `main` needs the new script before E8 closes. The token exposure is already in `follow-ups/E2-T3-ci-hardening.md`.

## Unverified

- Nothing ran on Linux, bash 5 or GitHub Actions. The CI total can differ a little from 99.11%; the margin to 80 is large. The PR's first run proves it.
- The script was run in a temporary repo, not with the real suite and pyproject. The build stage should run it once with both real data files. The version above without the `GIT_CONFIG_*` line was not run by itself.
- That a one-file artifact lands as `backend/.coverage.unit` after the download, and artifact names over re-run attempts. If the path is wrong, `combine` fails; it cannot pass in silence.
- The new GraphQL fields were not run (the factory guard blocks `gh api graphql`). A wrong query ends the run before any write (`epic_flow.py:29-30`), and the board then does not move until it is fixed. Not checked: whether a missing field returns null or an error. Null is skipped as in Decision 9; an error ends the run in `load()`, before any write. The field exists today.
- pip-audit was not run on diff-cover, chardet and jinja2. A finding there fails `security-gate`; the build should run the export and audit commands of `ci-security.yml:54,63`.
- The `COVERAGE_FILE` trap in the new unit test is read from `coverage/config.py:713`, not reproduced.
- Limits of the gate: untracked files are not in the changed-lines check (none in a CI checkout); a changed `src` path with a space or a non-ASCII letter fails even if covered; a later `omit` or `skip_empty` setting makes the changed-file check fail.
- The board can change before the PR opens; E2-T2 is in work.
- No demo value is used.
