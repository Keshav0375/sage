verdict: FAIL gate-guard-misses-job
sha: 4087419f2964fef1f33062b70c066f7762814f86

The three gates as committed cannot pass over a failed job. One finding stands: the test that must keep later gates correct does not see every job.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix | tests/ci/test_workflow_rules.py:65 (same regex: tests/ci/test_branch_rules.py:163) | `jobs()` splits on `^  ([A-Za-z0-9_-]+):[ \t]*\n`, so a job key with a trailing comment (`  backend-coverage: # E2-T4`) or in quotes is not seen as a job; its text joins the job above it | Add such a job with `run: false` and leave it out of the gate's `needs`: `gate_problems` returns `[]` (probed by all three reviewers); with the commented key all 66 tests and actionlint pass (probed by infra). On GitHub that job fails and the gate is green. A missing timeout or a duplicate shown name on it is not seen either. Breaks arch 14.3.1 point 8 ("each gate needs all jobs of its file") and ticket section 5 ("later files are checked with no edit"); E2-T4 adds the next job | code, infra (security: note) |
| note | tests/ci/test_workflow_rules.py:74 | `gate_problems` accepts `continue-on-error` in a gated file and `\|\| true` or `if:` on the gate step | Not in today's files, and no ticket or arch rule names it as a test. A job-level `continue-on-error: true` should make a failed job look like `success` in `needs` (GitHub behaviour, not run here). Cheap to reject in the same edit | code, security, infra |
| note | .github/scripts/branch_rules.py:54 | The PUT sends `contexts` without app ids; 7 of the 8 present checks are pinned to app 15368 | See "Dropped findings" 1. After the owner's run, check in the GET output that the three gates have `app_id` 15368 | security |

**Smallest fix:** in both files let the key end with `:[ \t]*(?:#.*)?\n` and allow optional quotes around the id; add a bad sample to `test_gate_needs_all_jobs` with a commented job key that is missing from `needs`.

## Result per lens

| Lens | Verdict | Report |
|---|---|---|
| code | FAIL (1 fix) | research/review-code.md |
| security | FAIL (1 fix, lowered to note here) | research/review-security.md |
| infra | FAIL (1 fix, same as code) | research/review-infra.md |

## Confirmed good

- `ci_gate.py results` exit codes (run by the code reviewer): failure 1, cancelled 1, skipped with no `changes` 1, skipped with `run=true` 1, skipped with no `run` output 1, failed `changes` 1, `{}` 1, empty 1, unset 1, invalid JSON 1; all success 0, skipped with `run=false` 0. I read the code and it agrees.
- `ci_gate.py changed` in a temp repo: rename out of `backend/` gives `run=true`; git error exits 1 and writes nothing; `docs/` plus `frontend/` gives `run=false`.
- Moved jobs against the old `ci.yml`: compared by program by the reviewers, and read side by side by me. Six are identical; `backend-static` has only the new import-border step. All 8 `env` values are the same.
- Each gate has `if: always()`, all jobs of its file in `needs`, no `name:`. No `paths` filter. The five concurrency groups differ.
- The 8 checks that `master` requires today keep their names and always run, so there is no gap before the owner's step.
- `branch_rules.py` payload against the present protection of `master` (GET only): `strict` and the five flags are kept; `enforce_admins` and the pull request rule get stronger; force push and deletion stay off; `restrictions` is absent today and stops the script if present. `main` is unprotected today. Both branches are read before the first PUT.
- tests/ci: 66 OK. Import rule and gateway policy tests: 7 passed. ruff, ruff format, actionlint and gitleaks (`origin/master..HEAD`): clean.

## Dropped findings

1. security, fix -> note, `branch_rules.py:54` (no app pin in the PUT). No concrete failure shown. The documented rule for `contexts` pins a check to the app that set it recently, and the owner step runs only after a green run of the three gates (docs/ci.md:129). No workflow asks for `statuses` or `checks` write, and the holder of the named PAT has wider ways in already. `contexts` only is also a recorded research decision.
2. security, note, `branch_rules.py:58` (approvals always 0): the ticket asks for 0.
3. security, note, gates run `ci_gate.py` from the PR checkout: a PR could change the jobs in `ci.yml` the same way before; not weaker.
4. code, note, `test_workflow_rules.py:94` (flow-style `on:`) and gate files named `.yaml`: no such file or convention here; the ticket names `ci-*.yml`.
5. infra, note, docs/ci.md:129 (no way back after the owner step): the ticket and plan.md put the present protection JSON in the PR text. The executor must do that; it is not a defect of the diff.

## Follow-ups (real, but outside this ticket)

- `epic-flow.yml:29` gives `PROJECT_TOKEN` to a script taken from the pull request, so a branch in this repo can read the token (forks get no secrets). It was so before this diff.
- A pull request retargeted to `master` starts no gate run until the next push, because `pull_request` uses the default types. `ci.yml` was the same.
- Owner, after the merge (D1): run `branch_rules.py`, check `app_id` in both GETs, then open PR 2.

## Not checked

- No run on GitHub: check names, gate behaviour on cancel, and the real PUT are proven only by the PR run and the owner's step.
- `check_pg_major.sh` ran only with a stub `psql`; the PR's `backend-integration` job uses a real PG17 server.
- mypy, the full unit and integration suites and compose were not run by the reviewers. pip-audit and trivy are not installed here.
