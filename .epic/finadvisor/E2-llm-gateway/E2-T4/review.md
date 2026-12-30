verdict: PASS
sha: 43ecc1eec2e94cd3f3938e615d611ad45cb63399

Diff reviewed: `origin/master...HEAD`. No `blocker` or `fix` finding stands. One part (code) said FAIL; its two `fix` findings are lowered to `note` below, with the reason.

## Result per review skill

| lens | part verdict | after confirmation | report |
|---|---|---|---|
| review-code | FAIL gate-guards-untested | PASS, 2 `fix` lowered to `note` | research/review-code.md |
| review-security | PASS | PASS | research/review-security.md |
| review-infra | PASS | PASS | research/review-infra.md |

## The two main questions

**Can the gate pass with coverage that is too low or not measured?** Too low: no way found, apart from rounding within 0.005 of the limit. Not measured: only an existing but empty or corrupt data file is skipped, and this can only lower the result. Exit codes from temp repos with the real script and pyproject:

| attack | exit |
|---|---|
| data file missing (one / both) | 1 / 1 |
| total 79.59; 79.99 | 2; 2 |
| total 79.995 (rounds to 80.00) | 0 |
| changed lines 89.19; 89.5; 89.995 | 1; 1; 1 |
| changed lines 90.0 (control) | 0, correct |
| changed file never imported, also in a folder without `__init__.py` | 1 |
| base ref does not exist | 128 |
| no base ref (push) | 0, by design: only the total limit applies |
| PR merge commit as HEAD, uncovered lines | 1 |
| integration data file present but empty or corrupt | 0, see note 3 |

`ci_gate.py results` with `backend-coverage` = failure, skipped, cancelled: exit 1 each; success: exit 0.

**Can `epic_flow.py` harm the live board?** No harm found, with a stubbed `gql` built from the board read of 2026-12-30. A PR opened for #514 gives 4 writes: #514 -> In progress, #374 -> Ready (existing rule), the usual view filter, and #377 `Ticket type` -> Story (the only new one).
- Both changed queries and the mutation are VALID against GitHub's public GraphQL schema (graphql-core, schema built with `assume_valid=True`); 2,100 nodes per page against a limit of 500,000.
- A set `Ticket type` is never written, also when it disagrees with the label. With all 161 types empty, none of the 10 epics is written.
- An error in the meta or items query stops the script before any write.

## Findings

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note 1 | backend/scripts/coverage_gate.sh:15 | No test pins the value 90 | `--fail-under=26` keeps the 5 gate tests green, because the test's changed lines are 25% covered. Needs a later edit of the limit. Fix: assert `below 90%` in `test_uncovered_changed_lines_fail`, or use 17 of 19 lines | code, infra |
| note 2 | backend/pyproject.toml:51 | No test pins `include_namespace_packages` | If the line is deleted, an unimported folder without `__init__.py` is not counted in the total. All src packages have `__init__.py` today, and on a PR the changed-file check still stops such a file | code |
| note 3 | backend/scripts/coverage_gate.sh:5 | An empty or corrupt data file is skipped with a warning | Exit 0 if the other file alone meets both limits. Missing data only lowers coverage, so it cannot hide a low value | code |
| note 4 | .github/workflows/ci-backend.yml:302 | No test pins that the base ref reaches the script | If the argument is removed later, `tests/ci` stays green and the 90% check stops | infra |
| note 5 | .github/scripts/epic_flow.py:97 | Epics are known only by `ORDER` | An epic added to the board before `ORDER` (a future E10) gets Story. All 10 epics on the board are in `ORDER` | code, security |
| note 6 | .github/scripts/epic_flow.py:152 | `status[epic]` raises KeyError if an `ORDER` epic is not on the board | Can stop after a status write. Old line, now also reached for #525, which is on the board | security |
| note 7 | .github/scripts/epic_flow.py:174 | A type set by hand between the read and the write is overwritten | A window of seconds, only for an item that was empty at the read | security |
| note 8 | backend/scripts/coverage_gate.sh:9-13 | Names with a space, `&` or non-ASCII letters fail | Fails closed (exit 1); no such file exists. The `<source>` guard and `--diff-filter=d` have no test | code |
| note 9 | .github/scripts/epic_flow.py:170-181 | The write loop in `main()` has no test | Replacing the write with `pass` keeps `tests/ci` green; the ticket asks only for the pure function | code |

## Acceptance criteria

1. Met: `test_coverage_gate.py:80`, `:95`, `:105`; 5 passed. Each fails when its feature is removed.
2. Open until the PR's CI run: read the `backend-coverage` log for `TOTAL` and a `Diff Coverage` section. The measured value is in `docs/ci.md:43`.
3. Met: `epic_flow.py:21`, `test_order_ends_with_e9`.
4. Met: `epic_flow.py:95-99`, `test_ticket_type_from_label`.
5. Met: `ci-backend.yml:306`; `tests/ci`: Ran 69 tests, OK.

## Dropped findings

- review-code `fix` on `pyproject.toml:51` and `coverage_gate.sh:15`, lowered to notes 1 and 2: the shipped code does the right thing in both cases (28.57% exits 2; 89.5% exits 1). Each failure needs a later, visible edit that weakens the gate. No criterion and no branch of the script is untested by this, and review-infra rated the same line as a note.
- `precision = 2` lets 79.995 pass as 80.00: dropped, no practical effect.
- `# pragma: no cover` and a `.PY` suffix exit 0: dropped, standard exclusion and not an importable module.

## Follow-ups (real, but outside this ticket)

- Small test hardening: notes 1, 2 and 4 (three asserts or cases).
- `epic_flow.py`: also skip the label `epic`, and tolerate an epic that is not on the board (notes 5 and 6).
- `PROJECT_TOKEN` given to a PR's script: already in `follow-ups/E2-T3-ci-hardening.md`.

## Not checked

- GitHub Actions behaviour (artifact paths, merge-commit checkout) and live GraphQL calls: the PR run is the first proof.
- The 99.11% figure and the integration suite with coverage were not rerun. Unit alone was: 602 passed, 89.86%.
- ruff and mypy were not rerun. `poetry check --lock` passed with Poetry 2.5.1, not CI's 2.1.2. pip-audit ran with its latest version, not CI's pin: no known vulnerabilities, 3 ignored.
- `execution.md` was not read by the reviewer (role rule) and was not given to the parts, so its claims were not compared one by one.
- The parts report no GitHub writes and no live run of `epic_flow.py`. review-code made read-only `gh` reads, and a hook refused one `gh api graphql` query, which it did not retry. `git status --short` in the worktree was empty at the end of each part.
