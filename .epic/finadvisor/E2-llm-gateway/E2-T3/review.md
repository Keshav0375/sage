verdict: PASS
sha: 21e2ffbaae4a4d30b5d691beb22f292bedbd8d21

The attempt 1 finding `gate-guard-misses-job` is fixed. No blocker or fix finding stands.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note | tests/ci/test_workflow_rules.py:86 | `gate_problems` rejects `\|\|` on the gate line but not a pipe or an `echo` prefix | `ci_gate.py results \| tee log` passes all 66 tests; the default run shell has no pipefail, so that gate would pass red. Not in today's files; no ticket or arch rule asks for this check. Option: require the exact line `run: python3 .github/scripts/ci_gate.py results` | code, security, infra |
| note | tests/ci/test_ci_workflow.py:46 | `job_block` still ends a block only at a bare next key | A correct `backend-coverage: # E2-T4` with its own `needs` makes `test_move_has_no_path_skip` fail and name `backend-integration`. It fails closed; a bare key passes | infra |
| note | tests/ci/test_workflow_rules.py:84-89 | The new checks also read comments | A comment with `continue-on-error`, or with `\|\|` or `if:` in the gate block, fails the test. Fails closed; no such comment today | code |
| note | tests/ci/test_workflow_rules.py:66 | `jobs()` reads every indent-2 key after `jobs:` as a job | A top-level block placed below `jobs:` would be read as jobs. Fails closed; no such file today | infra |

## Result per lens

| Lens | Verdict | Report |
|---|---|---|
| code | PASS | research/review-code.md |
| security | PASS | research/review-security.md |
| infra | PASS | research/review-infra.md |

## Attempt 1 finding: fixed

- `jobs()` (tests/ci/test_workflow_rules.py:63-67) now takes any non-comment key at indent 2 and strips quotes. tests/ci/test_branch_rules.py:19 imports it, so the second copy of the regex is gone. I read both files.
- Probes by the reviewers, in temp copies, with the job left out of `needs`: `extra: # comment`, `"extra":` and `'extra':` are reported on the GOOD sample and on copies of all three real files. In a copy of the repo, `test_gate_needs_all_jobs` fails for ci-backend.yml.
- With such a key, a missing timeout now fails `test_workflow_basics`, and a duplicate shown name fails `test_job_names_unique`.
- The new subtests can fail: with the old regex put back, 4 of them fail.
- The attempt 1 note on `continue-on-error`, `|| true` and an extra `if` on the gate is also covered, with a bad sample for each.

## Assertions in 21e2ffb

None removed or weakened (code and security compared old and new lines). The new key pattern matches every key that the old one matched, and gives the same jobs on the five real files. The assertions of `test_required_checks_are_job_ids` are unchanged. Seven subtests were added.

## The rest still holds

- `git diff 4087419..HEAD` touches only tests/ci/test_workflow_rules.py and tests/ci/test_branch_rules.py, so the attempt 1 "Confirmed good" list for the other files stands (history/attempt-2/review.md).
- I read the three workflows and `ci_gate.py` again: each gate has `if: always()` and needs every other job of its file; no `paths` filter; `contents: read`; no `secrets.`; all actions pinned to a SHA.
- tests/ci: 66 OK (Python 3.12 and 3.14). actionlint: exit 0. gitleaks over `origin/master..HEAD`: no leaks. Import rule and gateway policy tests: 7 passed.
- A correct `backend-coverage` job (E2-T4) with a bare key, listed in the gate, passes all tests; not listed, it fails.
- No reviewer ran `branch_rules.py` with a real `gh`; it ran only in the test suite with the stub. The worktree is clean.

## Dropped findings

1. security, note, `ci_gate.py results; true`: the run shell uses `-e`, so the step stops at the failed command and stays red. The `echo` prefix part is kept in the first note.
2. security, note, `branch_rules.py:54` (no app id in the PUT): carried from attempt 1 with no new evidence; it is an owner check below.

## Follow-ups (real, but outside this ticket)

- Owner, after the merge and a green run of the three gates (D1): run `python3 .github/scripts/branch_rules.py`, check in both GET outputs the required checks, `enforce_admins: true` and `app_id` 15368 for the gates, then open PR 2 with the path skip. The PR text must hold the present protection JSON and this command.
- E2-T4: write the `backend-coverage` key without a trailing comment, or widen `job_block` first.
- `epic-flow.yml:29` gives `PROJECT_TOKEN` to a script from the pull request branch. It was so before this diff.
- A pull request retargeted to `master` starts no gate run until the next push. `ci.yml` was the same.

## Not checked

- No run on GitHub: check names, the gate on cancel and the real PUT are proven only by the PR run and the owner step.
- `check_pg_major.sh` against a real PG17 server (the PR's `backend-integration` job does it).
- mypy, the full unit and integration suites and compose were not run in this review. pip-audit and trivy are not installed here.
