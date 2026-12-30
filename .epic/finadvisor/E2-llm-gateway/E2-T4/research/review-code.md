verdict: FAIL gate-guards-untested
sha: 43ecc1eec2e94cd3f3938e615d611ad45cb63399

No way was found to make `coverage_gate.sh` pass a tree whose real combined coverage is below the limits in CI as written. The one FAIL item is that two of the protections can be removed or lowered with every test still green.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/pyproject.toml:51 | `include_namespace_packages = true` has no test. | Delete the line: 5/5 tests pass. Then 40 covered statements plus 100 in `src/pkg/big.py` (no `__init__.py`, never imported), no base ref (push run) gives `TOTAL 40 0 100.00%`, exit 0. With the line: 28.57%, exit 2. Rule: missing test of a gate guard; arch 14.3 "limits never go down". | In test_coverage_gate.py add a case: large unimported file in `src/pkg/` without `__init__.py`, gate with no base, assert exit 2. |
| fix | backend/scripts/coverage_gate.sh:15 (test backend/tests/unit/test_coverage_gate.py:105) | The value 90 is not pinned. | `--fail-under=90` changed to `26`: 5/5 tests pass (the test's changed coverage is 25%). Removing the flag or diff-cover is caught. | Make the test's changed coverage just under 90: 56 base lines, then `def added(x):` + `y = x` + `return y` appended to a 40-line base, i.e. 16 more assignments plus the def (17 of 19 = 89.5%, run here: exit 1). Update the asserted total percentage. |
| note | backend/scripts/coverage_gate.sh:5 | A data file that exists but is unreadable or empty is skipped with a CoverageWarning. | `.coverage.integration` of 0 bytes, or garbage text, or valid with no lines, plus a good unit file: exit 0, so "integration not measured" passes. It cannot pass coverage that is too low: combine is a union, so missing data only lowers total and changed coverage, and unit alone met both limits. In CI a broken pytest run also fails its own job. | Optional: fail if `coverage debug data --data-file=<f>` reports no data for either file, before combine; or say so in docs/ci.md:44. |
| note | backend/scripts/coverage_gate.sh:11 and :9 | The `<source>src</source>` guard and `--diff-filter=d` have no test. | Removing either leaves 5/5 green. Without the filter a PR that deletes a src file would fail falsely. | Add a deletion case; the source guard can stay untested. |
| note | backend/scripts/coverage_gate.sh:12-13 | `for f in $files` splits on spaces, and git quotes non-ASCII names; `&` is XML-escaped; `src/src/x.py` is reported as `src/x.py`. | A fully covered `src/café.py` gives exit 1 `"src/caf\303\251.py" is not in coverage.xml`; `src/my file.py`, `src/a&b.py`, `src/src/mod.py` also exit 1. Fail closed only; no such name exists today. | `git -c core.quotePath=false diff ...` and `while IFS= read -r f`. |
| note | backend/pyproject.toml:50 | `precision = 2` rounds 79.995 up to 80.00. | 15999/20000 and 39999/50000 exit 0. Needs thousands of statements landing within 0.005 of the limit; 79.99 and 79.59 exit 2. | None needed. |
| note | .github/scripts/epic_flow.py:97 | Epics are recognised only by `ORDER`, not by the `epic` label. | An epic added to the board before `ORDER` is updated (for example E10) gets `Ticket type` Story. All open `epic` issues today are in ORDER. The old closed v2 epics (for example #117, also on project 7) are not in ORDER; they are written only if the items query still returns them (not checked). | `if num in ORDER or "epic" in labels or current`. |
| note | .github/scripts/epic_flow.py:170-181 | The write loop in `main()` has no test (the ticket asks only for `ticket_type`). | Replacing `set_option(...)` with `pass` leaves tests/ci green. Exercised here with a stub. | Optional stubbed `main()` test. |

## Attacks on coverage_gate.sh
Temp git repos in the scratchpad, real pyproject.toml and script, worktree backend venv (coverage 7.17.4, diff-cover 12.1.1). Scripts: attack*.py, mutate.py, stub.py in /private/tmp/claude-501/s/498598513722/scratchpad.

| attack | exit | exit 0 wrong? |
|---|---|---|
| integration data file missing / both missing | 1 / 1 | |
| integration data 0 bytes | 0 | yes as "not measured"; cannot hide low coverage (note) |
| integration data garbage | 0 | same |
| integration data valid, no lines | 0 | same |
| both data files 0 bytes | 1 (No usable data files) | |
| total 79.59; 79.99 | 2; 2 | |
| total 79.995 (15999/20000); 79.998 | 0; 0 | rounding, note |
| changed lines 89.19; 89.5; 89.95; 89.995 | 1; 1; 1; 1 | |
| changed lines 90.0 (control) | 0 | no |
| unimported new file at top level | 1 | |
| unimported new nested folders without `__init__.py` | 1 | |
| unimported in `new-pkg/`, `a.b/`, `.hidden/`, `1_x.py`, `x-y.py`, `[x].py` | 1 | |
| space in file name; space in dir name | 1; 1 | |
| non-ASCII name unimported; fully covered | 1; 1 | second is a false fail, note |
| `&` name; `src/src/mod.py` | 1; 1 | |
| rename with uncovered additions | 1 | |
| same basename in two folders, either one uncovered | 1 | |
| `.PY` suffix | 0 | no: not an importable module on Linux |
| `# pragma: no cover` on a whole function | 0 | no: standard coverage exclusion, visible in review |
| deletion only | 0 | no |
| base ref does not exist; no merge base | 128; 128 | |
| empty base ref; no base argument | 0; 0 | no: intended for push; on a PR `github.base_ref` is always set |
| stale coverage.xml, data consumed | 1 | |
| stale .coverage and coverage.xml, new low data | 2 | |
| PR merge commit as HEAD, uncovered PR lines | 1 | |
| merge commit HEAD, base moved on afterwards | 1 | |

## Acceptance criteria
1. Met: backend/scripts/coverage_gate.sh:5-15; tests test_coverage_gate.py:80 `test_combine_counts_both_jobs`, :95 `test_total_below_limit_fails`, :105 `test_uncovered_changed_lines_fail`.
2. Unmet until the PR's CI run (no job log exists yet). Wiring at .github/workflows/ci-backend.yml:263-302; measured value at docs/ci.md:43. No test id. Read the log for `TOTAL` and a `Diff Coverage` section.
3. Met: .github/scripts/epic_flow.py:21; tests/ci/test_epic_flow.py:45 `test_order_ends_with_e9`.
4. Met: epic_flow.py:95-99; tests/ci/test_epic_flow.py:49 `test_ticket_type_from_label`.
5. Met: ci-backend.yml:306; tests/ci/test_workflow_rules.py:168 `test_gate_needs_all_jobs`, :331 `test_workflow_basics`.

## Each new test with its feature removed (mutated copies)
| test | mutation | fails? |
|---|---|---|
| test_combine_counts_both_jobs | `fail_under = 0` (its own 52%-alone asserts) | yes |
| test_total_below_limit_fails | `fail_under` 0 or 79; `precision` removed | yes |
| test_uncovered_changed_lines_fail | diff-cover replaced by `true`; `--fail-under` removed; `coverage report` removed; `relative_files` removed | yes (`--fail-under=26`: no) |
| test_missing_data_file_fails | integration file dropped from combine | yes |
| test_changed_file_missing_from_report_fails | grep loop emptied | yes |
| test_order_ends_with_e9 | 525 removed | yes |
| test_ticket_type_from_label | always Story; set-value guard removed; epic guard removed | yes |

## Checked and fine
- tests/ci: `python3 -m unittest discover -s tests/ci -p "test_*.py"` -> `Ran 69 tests in 3.286s` / `OK`.
- `pytest tests/unit/test_coverage_gate.py -v` -> `5 passed in 1.47s`.
- main() with stubbed gql: null `type` ok (writes Spike, Story); `types` null or `{}` ok (skipped, no write); option missing ok; 525 in ORDER and on the board ok. A missing `types` key gives KeyError, but GraphQL returns the alias as null. An ORDER epic absent from the board gives KeyError (525 and earlier): older pattern, and #525 is on project 7 with status Ready.
- upload-artifact v7.0.2 and download-artifact v8.0.2 SHAs equal the tag refs.
- backend-coverage has no `if`, so a failed test job skips it; test jobs and gate are all in `backend-gate` needs.
- `git status --short` in the worktree is empty.

## Not checked
- The workflow on GitHub Actions (artifact path after download, fetch-depth, Linux paths): needs the PR run.
- New GraphQL fields against GitHub: not run, by instruction.
- Full unit and integration suites, the 99.11% figure, lock file and pip-audit: not rerun.
- ruff and mypy: not rerun.
