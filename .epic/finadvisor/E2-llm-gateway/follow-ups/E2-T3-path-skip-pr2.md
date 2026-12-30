# CI PR 2: `changes` job and path skip in ci-backend.yml

- type: story, epic: E2, human only: no; blocked by `E2-T3-run-branch-rules.md`
- from: E2-T3, decision D1, criterion 8 (second half)

## Why
The path skip is safe only when the gates, not the old job names, are required.

## What to do
- Add job `changes` (shown name `backend-changes`, `fetch-depth: 0`, `ci_gate.py changed`) to `ci-backend.yml`, and `needs: changes` plus `if: needs.changes.outputs.run == 'true'` on its work jobs only. Add `changes` to the gate's `needs`.
- Replace `test_move_has_no_path_skip` with `test_work_jobs_need_changes`. No job in `ci-security.yml` or `ci-compose.yml` gets `needs: changes`.
- Put the `gh api` output that shows the required gates in the PR.
- Coverage job of E2-T4: see decision D2.
