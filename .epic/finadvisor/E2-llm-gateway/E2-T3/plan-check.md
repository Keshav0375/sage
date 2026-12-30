verdict: PASS

E2-T3 plan check, attempt 1. Worktree at dbd5246 (= origin/master). Read only; no test, workflow or branch_rules.py was run. Paths are relative to the worktree unless stated.

| check | result | evidence (file:line or command) |
|---|---|---|
| Every criterion has a test with the ticket's exact name, or "after merge" | ok | ticket criteria 1-10 against plan.md "Criteria" and edits 1-4: all named tests match; `test_expected_major_file_holds_17` exists in `tests/ci/test_check_pg_major.py` (class `RepoFilesTest`), `test_real_repo_is_clean` at `backend/tests/test_check_no_litellm.py:51` |
| "after merge" reasons hold | ok | criterion 8 second half (`test_work_jobs_need_changes`) and criterion 9 live output: D1 in decision.md and ticket section 3 (owner's `gh` login, order merge, script, PR 2). Everything testable now has a test |
| Paths and symbols exist or are new | ok | `ci.yml:3-16,19-29,32-346`, `epic-flow.yml:25` (`actions/checkout@v4`), `pr-ticket.yml:11-13`, `check_pg_major.sh:11,20`, `check_no_litellm.sh:10,15`, `test_ci_workflow.py` (20 tests, `job_block`), `backend/src/main.py:117`; `.github/scripts` holds only `epic_flow.py`, so `ci_gate.py` and `branch_rules.py` are new |
| Repo grep for `ci.yml` | ok, nothing missed | `grep -rnI "ci\.yml\|workflows/ci\b" .`: 11 hits in 7 files, the same as the plan's table; `test_check_pg_major.py` temp name correctly kept |
| Callers of shared changed names | ok | `git grep check_pg_major\|check_no_litellm\|job_block`: only `ci.yml:90,225` (moved byte for byte), `test_check_no_litellm.py`, docs and the scripts themselves |
| Change-together (CI job or workflow) | ok | plan edit 1 (`test_ci_workflow.py` JOBS), gate `needs` in edits 8-10, `docs/ci.md` edit 16, `docs/repo-layout.md` edit 17 |
| Arch match | ok | arch 14 section 14.3 table and 14.3.1 points 2-8 (file names, gate names, `always()`, job ids, paths, concurrency, pins); 17.2 import borders; 16.4 step 15. Classic protection with `enforce_admins` against point 1 "rulesets" is recorded (decision.md, research Decision 1). The path-filter rule covers `ci-*.yml` and `eval-smoke.yml`, the seven PR workflows of 14.3 |
| Stale providers, finadvisor-map rules | ok | only the existing `ANTHROPIC_*` values move with their jobs (ticket: move as they are); no Python under `backend/src` changes |
| Scope | ok | edits 1-17 map to ticket sections 1-5; one extra safety test; nothing out of scope added |
| Commands exist | ok | `Makefile` has `deps-up`, `deps-down`, `test-unit`, `test-integration`; `actionlint` and `psql` are installed; `ENV_FILE` is set by `factory/sde/scripts/worktree.py` for slot runs. Not run |
| No `changes` job, `needs: changes` or path skip in a workflow | ok | edits 8-10 copy the moved blocks and add only gates; `test_move_has_no_path_skip` asserts no job-level `needs`/`if`, no `changes:` job, no `needs.changes` |
| Never runs `branch_rules.py` against the live repo | ok | not in "Commands to prove it"; tests run it with `PATH` = stub dir only; the import test relies on the `__main__` guard; the live run is the owner's follow-up |
| pr-ticket.yml concurrency cannot leave a blocking cancelled `ticket-title` | ok, cannot block | see below |

## pr-ticket.yml concurrency

Rule: group `pr-ticket-<PR number>`, `cancel-in-progress: true`. A run is cancelled only by a later run of the same PR, and `ticket-title` has no job-level `if` or `needs`, so the surviving latest run always reports it.
- `synchronize`: the cancelled run belongs to the old head SHA. Required checks count only on the latest SHA.
- `opened` then `edited`, `reopened` or `ready_for_review` (same SHA): GitHub docs, "Troubleshooting required status checks": "required status checks only evaluate the latest check suite for each workflow". The newer run replaces the cancelled one.
- `factory/sde/scripts/ship.py:63-68` treats bucket `cancel` as failed, but `gh pr checks` keeps only the newest run per name, workflow and event (cli/cli `pkg/cmd/pr/checks/aggregate.go`, `eliminateDuplicates`), and ship.py also waits until nothing is pending.
- Left open: not observed on a live run. A run cancelled by hand with no later run would need a re-run, as today.

## Notes (not failures)
- D1 says "two follow-ups"; the plan writes one file holding both (owner script run, PR 2). Two files would keep "human only" and "story" apart.
- The ticket asks for the present protection JSON in the PR; the plan gives it flattened (`.enabled` as plain booleans). All values are there; the full GET is in `research/branch-protection.md` (a).

## Fix
none
