verdict: PASS
sha: 43ecc1eec2e94cd3f3938e615d611ad45cb63399

No blocker or fix. As committed, I found no way for `backend-gate` to go green with coverage not measured, measured on the wrong `src` files, or below the limits. Actions-only behaviour (artifact paths, merge-commit checkout) is UNVERIFIED until the PR's CI run.

| severity | file:line | defect | how it fails (rule) | fix |
|---|---|---|---|---|
| note | .github/workflows/ci-backend.yml:302 (pin would go by tests/ci/test_ci_workflow.py:97) | No test pins that the base ref reaches `coverage_gate.sh` | In a scratch copy I removed `${BASE_REF:+"origin/$BASE_REF"}`: all 69 tests/ci still pass, and a PR job would then skip the 90% check and stay green (rule: a gate must not pass red) | In tests/ci assert the `backend-coverage` block holds `BASE_REF: ${{ github.base_ref }}` and `${BASE_REF:+"origin/$BASE_REF"}` |
| note | backend/scripts/coverage_gate.sh:15 | The value 90 is not pinned by a test | `test_uncovered_changed_lines_fail` covers 25% of changed lines, so `--fail-under=26` would still pass it (rule: limits only go up, arch 14.3) | In that test add `assert "below 90%" in out` |

## Checked and fine
- Gate results, `ci_gate.py results` run locally with NEEDS JSON, the other three jobs success: backend-coverage failure exit=1, skipped exit=1, cancelled exit=1, success exit=0.
- `needs` and skip: ci-backend.yml gate lists all four jobs. No `changes` job, so a skipped result is never allowed. A failed test job skips `backend-coverage`, and the gate fails.
- argv in `bash -ec`: BASE_REF=master gives `[scripts/coverage_gate.sh] [origin/master]` (argc=2). BASE_REF empty (push) gives `[scripts/coverage_gate.sh]` (argc=1), so only the total limit applies on push.
- Checkout: `fetch-depth: 0` fetches all branches, so `origin/<base>` exists (from documented checkout behaviour, not run). On a PR, HEAD is the merge commit, and `origin/base...HEAD` then holds only the PR's changes. A missing ref makes `git diff` fail under `set -e`, so it fails closed.
- Artifacts: each upload is one hidden file with `include-hidden-files`, so it sits at the artifact root. `merge-multiple` with `path: backend` puts both at `backend/.coverage.*`. A missing or misplaced file makes `coverage combine` fail (`test_missing_data_file_fails`). Behaviour on Actions is UNVERIFIED.
- Re-run of failed jobs: `overwrite: true` replaces an artifact when a test job runs again. A re-run of `backend-coverage` alone reads the earlier attempt's artifacts of the same run and SHA.
- Failing tests are not hidden: a temp project with a failing test and the CI flags gave exit=1, and through `| tee` with `pipefail` exit=1.
- Unit step run locally with the CI flags: `602 passed, 126 deselected`, exit=0, `.coverage.unit` written.
- Right files: coverage.xml from the real unit data has `<source>src</source>`, and 33 of 33 tracked `src/*.py` files are listed (1568 statements, as docs/ci.md says).
- Changed lines, probe with the real pyproject and script: an uncovered `src/pkg/mod.py` beside a covered `src/mod.py` gives "25.0%, Missing lines 3-5, below 90%". A new unimported file in a directory without `__init__.py` gives 0%, below 90%.
- Outside `src` (`backend/scripts`, `backend/migrations`) neither limit measures anything. That is the ticket's `source = ["src"]`, not a defect.
- Unit data alone is 89.86%, above 80. The total limit therefore does not prove integration ran, but the explicit two-file `combine` does.
- tests/ci: `Ran 69 tests in 3.267s` / `OK`.
- actionlint 1.7.12 on all workflows: no output, exit=0.
- Action SHAs match their tags by `git ls-remote`: upload-artifact v7.0.2, download-artifact v8.0.2, checkout v4.2.2, setup-python v5.6.0. The new job has `timeout-minutes` and keeps the read-only token.
- Lock diff: adds only chardet 7.8.0, diff-cover 12.1.1, jinja2 3.1.6. The only removed line is the old content-hash.
- `poetry check --lock`: exit=0 (deprecation warnings only), with local Poetry 2.5.1, not CI's 2.1.2.
- docs/ci.md and docs/repo-layout.md match the code: limits 80 and 90, job, needs, script path.
- Worktree: `git status --short` empty at the end. The ignored `.coverage.unit` from my run was moved to the scratchpad. Nothing written to GitHub, `epic_flow.py` not run.

## Not checked
- Integration suite with coverage and the combined gate on real data (the 99.11% figure) -> not run; no workflow defect depended on it.
- The `backend-coverage` job on GitHub Actions -> only the PR's CI run can show it. Read that log for a `Diff Coverage` section.
- `pip-audit` on the three new packages -> not run; `ci-security` runs it on the PR.
- Poetry 2.1.2 `check --lock` -> not run.
- PR gate time under 12 minutes with the new serial job -> not measured.
- `epic_flow.py` logic -> outside this lens.
