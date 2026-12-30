verdict: PASS
sha: 21e2ffbaae4a4d30b5d691beb22f292bedbd8d21

Attempt 1 finding (gate-guard-misses-job, commented or quoted job key) is FIXED. The three notes below do not block.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | tests/ci/test_ci_workflow.py:46 | `job_block` ends a block only at a bare next key (`^  [a-z][a-z0-9-]*:\n`) | A correct `backend-coverage: # E2-T4` with `needs`, listed in the gate, fails `test_move_has_no_path_skip`, because the `backend-integration` block absorbs its `needs:`. It fails closed, with a message that names the wrong job. A bare key passes. | Let the lookahead allow `[ \t]*(#.*)?\n`, or build the block from `jobs()` |
| note | tests/ci/test_workflow_rules.py:86 | The gate hiding check looks for `\|\|` but not for a pipe | `ci_gate.py results \| tee log` passes all 66 tests and actionlint. The default run shell has no pipefail (`bash -e -c 'false \| tee /dev/null'` gives rc 0), so the gate would pass red. Not in today's files; no ticket or arch rule asks for this check. (`; true` also passes the tests but is harmless under `-e`.) | Require the `run:` line to be exactly `python3 .github/scripts/ci_gate.py results` |
| note | tests/ci/test_workflow_rules.py:66 | `jobs()` now takes every indent-2 non-comment line after `jobs:` as a job key | A future top-level `env:` or `permissions:` written below `jobs:` would be read as jobs and fail the tests (by reading, not probed). Fails closed; no such file today. | None needed now; stop the body at the next indent-0 key if it appears |

## Runs
- `python3 -m unittest discover -s tests/ci -p "test_*.py"` (3.14.8): `Ran 66 tests in 3.546s` / `OK`. python3.12: `Ran 66 tests in 3.328s` / `OK`.
- `actionlint`: no output, `exit=0`.

## Probes (temp copy of HEAD under the session scratchpad; a failing job `run: false` in ci-backend.yml)
| probe | result |
|---|---|
| unlisted `extra: # later`, `"extra":`, `'extra':`, `extra : # c`, `extra: &a`, commented key after the gate | each fails `test_workflow_rules.WorkflowRulesTest.test_gate_needs_all_jobs` (file='ci-backend.yml') |
| listed `extra: # c` or `"extra":`, no timeout-minutes | fails `test_workflow_basics`: `job extra has no timeout-minutes` |
| listed `extra: # c` or `"extra":`, `name: compose` | fails `test_job_names_unique`: `['compose']` |
| correct `backend-coverage` (needs unit and integration, timeout, SHA pins, listed in the gate) | 66 OK, actionlint 0 |
| the same, not listed | fails `test_gate_needs_all_jobs` (correct) |
| the same, listed, key with a comment | fails `test_move_has_no_path_skip` (wrong reason, note 1) |

## Checked and fine
- Delta: `git diff 4087419..HEAD` touches only tests/ci/test_workflow_rules.py and tests/ci/test_branch_rules.py. `.github`, docs, scripts and backend are identical, so the attempt 1 results for them hold (gates, `needs`, pins, triggers, concurrency, moved jobs, required check names). `origin/master` is the merge base (dbd5246).
- New rules (`continue-on-error`, `||` in the gate, a second `if` in the gate) are strict in the safe direction; the three real files pass, and bad samples in `test_gate_needs_all_jobs` cover each one and four key forms.
- `test_branch_rules.py` now imports `jobs` from `test_workflow_rules`; it loads under `discover -s tests/ci`, which is what job `backend-static` runs.
- tests/ci runs in CI (ci-backend.yml, step "CI scripts and workflow policy tests"), so these guards apply to later pull requests.
- branch_rules.py was read, and ran only inside the test suite with the stub `gh` (PATH holds only the stub, HOME and GH_CONFIG_DIR are temp). No real GitHub call.
- Worktree unchanged: `git status --short` empty, HEAD still 21e2ffb.
- Attempt 1 notes on `continue-on-error`, `|| true` and gate `if:` are now covered for the gate (and `continue-on-error` for the whole file).

## Not checked
- A real GitHub Actions run -> not pushed; check names and gate behaviour are by reading.
- A real `gh` or any GitHub setting -> forbidden for this review.
- ruff, mypy, unit, integration and compose -> not rerun; the delta is tests/ci only.
- Cost, destroy, IAM, network, secrets, Kong, compose config -> no such file changed.
