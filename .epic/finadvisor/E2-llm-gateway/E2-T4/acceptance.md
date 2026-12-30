verdict: PASS
sha: 43ecc1eec2e94cd3f3938e615d611ad45cb63399

All runs: `worktree.py run E2-T4` with PYTHONDONTWRITEBYTECODE=1, by the acceptance check.

| criterion | met / not met / after merge | evidence |
| --- | --- | --- |
| 1. Three coverage gate tests pass; the changed-lines one runs the script in a temp repo and fails if diff-cover reports no lines | met | `pytest tests/unit/test_coverage_gate.py -v`: 5 passed, 0 skipped, including the three named. `test_coverage_gate.py:105-119` asserts exit 1, `Missing lines`, `src/mod.py`, and no `No lines with coverage information`. In a scratch copy with the `diff-cover` line of `coverage_gate.sh` replaced by `true`, `test_uncovered_changed_lines_fail` failed (1 failed, 4 passed). |
| 2a. The `backend-coverage` job log of the PR shows the combined total and the diff-cover result | after merge (read from the PR's CI run, which does not exist yet) | Read with `gh pr checks <pr>`, then `gh run view --job <backend-coverage job id> --log`. Look for the `TOTAL` line, the `Diff Coverage` section and `No lines with coverage information in this diff.` A log with no `Diff Coverage` section is a failure even if the job is green. Local proof: both suites with coverage (unit 602 passed; integration exit 0), then `coverage_gate.sh origin/master`: exit 0, `Combined 2 files`, `TOTAL 1568 16 98.98%`, `Diff Coverage`, `No lines with coverage information in this diff.` |
| 2b. The PR states the value measured before the limit was set | met | `docs/ci.md:43` (99.11%, 1568 statements, 14 missed, 38894fe) and the message of 43ecc1e (same figures). The ship.py PR body is fixed, so these carry the value. |
| 3. `test_order_ends_with_e9` (ten entries, E9 last) | met | `unittest discover -s tests/ci -v`: that test ok; `.github/scripts/epic_flow.py:21` ends with 525; the test asserts length 10 and last 525. |
| 4. `test_ticket_type_from_label` | met | Same run: ok. It asserts spike, bug, story, no type label (Story), a set value stays, and an epic gets none. |
| 5. `test_gate_needs_all_jobs` and `test_workflow_basics` pass, so `backend-gate` needs `backend-coverage` | met | Same run: both ok (69 tests, OK). `ci-backend.yml` has `backend-coverage` in the gate `needs`. In a scratch copy without it, `test_gate_needs_all_jobs` failed and named `backend-coverage`. |

Other checks: `git status --porcelain` empty, HEAD equals the sha in tests.md and review.md, no `__pycache__` under `.github`. The diff (10 files) is all ticket work. It adds no secret, `.env` file, TODO/FIXME, `noqa`, `type: ignore`, xfail or lower limit; the one new `skipif` (no checkout, git or bash) did not skip here. No Claude attribution in the commits. No `changes` job or `if:` on the new job (D2). `epic_flow.py` was not run against the live board.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- Read the PR's `backend-coverage` log as in row 2a. UNVERIFIED until then: artifact paths after download and the Linux total.
- UNVERIFIED: the new `epic_flow.py` GraphQL fields and `Ticket type` writes against the live board.
- The local total was 98.98% (16 missed) against the recorded 99.11% (14 missed). The limit is 80.
- `follow-ups/E2-T4-gate-test-hardening.md` (review notes) and `follow-ups/E2-T4-epic-flow-on-main.md` (plan).
