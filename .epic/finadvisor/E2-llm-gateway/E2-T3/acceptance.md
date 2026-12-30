verdict: PASS
sha: 21e2ffbaae4a4d30b5d691beb22f292bedbd8d21

All commands were run by the acceptance checker in the worktree. `run` means `python3 -I factory/sde/scripts/worktree.py run E2-T3 --`.
T = `run python3 -B -m unittest discover -s tests/ci -p 'test_*.py' -v` : "Ran 66 tests ... OK", exit 0.
P = `run sh -c 'cd backend && poetry run pytest -p no:cacheprovider tests/unit/test_import_rules.py tests/test_check_no_litellm.py -v'` : 7 passed, exit 0.
M = `python3 -I -B <scratchpad>/accept/mut.py` : the rule functions on altered in-memory copies of the real ci-backend.yml.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. Three new files, no `ci.yml`, present tests keep passing | met | `ls .github/workflows`: ci-backend, ci-compose, ci-security, epic-flow, pr-ticket (no ci.yml). T: `test_every_job_is_present` ok, `test_top_level_permissions_are_read_only` ok, all other `test_ci_workflow` tests ok. Comparison with `origin/master:ci.yml`: the 7 job ids are present; 6 job bodies are identical (comments and blank lines ignored), `backend-static` gains only the import-borders step |
| 2. `test_gate_needs_all_jobs`, `test_no_workflow_path_filter` | met | T: both ok. M: a job removed from `needs` gives "gate needs [...], jobs are [...]"; no `if: always()` gives "gate has no if: always()"; `paths:` under `on:` gives ['paths:']; unaltered file gives [] |
| 3. `test_gate_results`, `test_changed_paths` | met | T: both ok. Their cases (tests/ci/test_workflow_rules.py, read) match the criterion's pass, fail and path lists, including `.md` under prompts/, docs/contracts/, warehouse/ and the push event |
| 4. `test_workflow_basics`, `test_deploy_files_call_no_ingest_or_eval` | met | T: both ok. M: a deploy sample calling eval-run.yml gives "deploy-x.yml calls eval-run.yml"; the test also covers index.yml samples |
| 5. `test_changes_job_name` | met | T: ok. It fails samples with a missing or wrong name; no real file has a `changes` job in PR 1 |
| 6. `test_job_names_unique` | met | T: ok. It asserts a two-file clash returns ['lint'] and the real files return [] |
| 7. Import rules; `backend-static` runs the file | met | P: `test_import_rules` PASSED, `test_bad_import_fails` PASSED (asserts five bad lines). .github/workflows/ci-backend.yml:90 runs `pytest tests/unit/test_import_rules.py -q` in `backend-static` |
| 8a. `test_move_has_no_path_skip` (PR 1) | met | T: ok. `grep needs:/if:` over ci-*.yml: only the three gates and one step-level `if: always()` in compose |
| 8b. PR 2 `test_work_jobs_need_changes`, `gh api` output in PR 2 | after merge | D1: only PR 1 ships here |
| 9a. Three `test_branch_rules` tests with stubbed `gh` | met | T: `test_payload_master`, `test_payload_main_has_no_ticket_title`, `test_required_checks_are_job_ids` ok. The stub is the only thing on PATH |
| 9b. Live `branch_rules.py` and `gh api` output (required checks, `enforce_admins: true`) | after merge | Owner step, D1. Script not run with a real `gh` |
| 10. `test_expected_major_file_holds_17`, `test_real_repo_is_clean`, `check_pg_major.sh` on PG17 | met | T: ok. P: PASSED. `run --slot integration` with `make deps-up`, env exported from `$ENV_FILE`, `bash scripts/check_pg_major.sh`, `make deps-down`: exit 0, "check_pg_major: ok, PostgreSQL 17 (server_version_num=170010)" |

## Other checks
- `git status --porcelain` empty; HEAD equals the sha in tests.md and review.md.
- `git diff --stat origin/master...HEAD`: 16 files, all within the ticket.
- `gitleaks git --log-opts=origin/master..HEAD`: 3 commits, no leaks. No env file in the diff. No new noqa, type: ignore, xfail or skip. No Claude attribution in the 3 commits.
- `run bash scripts/check_no_litellm.sh`: exit 0.
- Live protection, read-only GET: `master` has the 8 old required checks (compose, ticket-title, backend-static, backend-unit, backend-integration, pip-audit, gitleaks, trivy), `enforce_admins` false, `strict` false; `main` returns 404 "Branch not protected". Nothing here changed it.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- Owner: after the merge and a green run of the three gates, run `python3 .github/scripts/branch_rules.py`, then check `gh api repos/Keshav0375/FinAdvisor/branches/{master,main}/protection` shows the new required checks and `enforce_admins: true`. The PR text should hold the command and the present protection JSON.
- PR 2, after the gates are required: add the `changes` job and path skip to ci-backend.yml, replace `test_move_has_no_path_skip` with `test_work_jobs_need_changes`, and put the `gh api` output in that PR.
- Unverified until CI runs on the PR: the check names, gate behaviour and jobs on GitHub.
