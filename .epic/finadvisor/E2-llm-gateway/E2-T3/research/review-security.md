verdict: PASS
sha: 21e2ffbaae4a4d30b5d691beb22f292bedbd8d21

Attempt 2. The attempt 1 finding (gate-guard-misses-job) is fixed. No blocker or fix finding.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | tests/ci/test_workflow_rules.py:86-96 | The gate guard is a text check: `ci_gate.py results; true` on the gate line, or `run: echo python3 ... results`, returns `[]` (probed). | A later PR that writes this makes its gate always green. No committed file does, and no ticket or arch rule asks the test to catch deliberate edits (same trust level as editing ci_gate.py). | Optional: require the exact line `        run: python3 .github/scripts/ci_gate.py results`. |
| note (carried, no new evidence) | .github/scripts/branch_rules.py:54 | PUT sends `contexts` without app ids (dropped in attempt 1 with a reason). | - | Owner checks `app_id` 15368 in the GET after the run. |
| note (before the diff) | .github/workflows/epic-flow.yml:29; pr-ticket.yml:36 | PROJECT_TOKEN reaches `pull_request` jobs (attempt 1 follow-up). | A same-repo branch can read the PAT. | Outside this ticket. |

## Attempt 1 finding: fixed
tests/ci/test_workflow_rules.py:63-67 (test_branch_rules.py:163 now calls the same `jobs()`). Probe in a temp copy in the scratchpad, on all three ci files: a job left out of `needs` with key `probe: # c`, `"probe":`, `'probe':`, `"probe": # c`, `probe : ` or `probe: &a` is reported. With `probe: # c` added to ci-backend.yml, the suite fails in `test_gate_needs_all_jobs` (the only other 2 errors are .gitleaks.toml and .trivyignore, not copied, and they occur without the probe too). Only the YAML explicit-key form `? probe` / `:` is not seen; nobody writes workflows that way, so not a finding.

## Delta 21e2ffb, old vs new lines
- test_branch_rules.py: removed only `import re` and the three parse lines; replaced by `jobs(path.read_text())`. The assertions on REQUIRED_CHECKS are unchanged.
- test_workflow_rules.py: removed only the two parse lines of `jobs()`. The new pattern matches every key the old one matched, so basics, unique-name and changes-name checks see no fewer jobs. Added: `continue-on-error`, `||` and extra-`if` checks with bad samples. No assertion removed or weakened.

## Per file (unchanged since 4087419, re-checked)
| file | permissions | secrets | pull_request_target | pins | gate |
|---|---|---|---|---|---|
| ci-backend.yml | `contents: read` :10-11, no job override | no `secrets.`; run-id and unused values :34-38, :96-97, :136, :172-180 | none (:3-7) | :44, :47, :103, :106, :189, :192, :241 full SHA with tag | :235-246 `always()`, needs all 3 jobs |
| ci-security.yml | :12-13 | none | none (:3-9) | :43, :46, :72, :93, :116; scanner binaries SHA-256 :79, :98 | :110-121 needs all 3 jobs; no `continue-on-error` |
| ci-compose.yml | :10-11 | none; throwaway values :42-49 | none (:3-7) | :29, :57 | :51-62 needs `compose` |

Gate bypass at run time: scripts/ci_gate.py:48-63 is unchanged; a `skipped` job fails in a file with no `changes` job, so a job-level `if: false` on a scanner still turns the gate red.

## Checked and fine
- Secrets: `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact`: "3 commits scanned ... no leaks found", exit 0.
- `python3 -B -m unittest discover -s tests/ci`: 66 tests OK. actionlint: exit 0.
- branch_rules.py: read; unchanged. Its tests run it with `PATH` set to a stub `gh` only (test_branch_rules.py, `run_script`). The real `gh` was not used.
- Attempt 1 results for unchanged files hold: the delta touches only the two test files, so scripts, workflows, pins, `${{ }}` use and subprocess argument lists are as reviewed.
- No app, route, compose, lock file or Dockerfile change.
- Worktree clean after the review.

## Not checked
- pip-audit, trivy, zizmor -> not run: not installed (attempt 1); no lock or Dockerfile change.
- Real GitHub runs and the branch protection PUT -> needs a push and the owner's step.
- Attempt 1 GET results (branch protection, tag-to-SHA) -> not re-read; those files did not change.
