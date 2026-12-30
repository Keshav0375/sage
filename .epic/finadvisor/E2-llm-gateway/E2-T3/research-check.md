verdict: PASS

E2-T3 research check, attempt 1, 2026-12-30. Worktree at `dbd5246` (equal to `origin/master`). Read only, GET calls only. No test or workflow was run.

| claim or check | result | evidence |
|---|---|---|
| Criteria 1-10 mapped | all covered | research.md "Criteria" rows 1-10 and "Tests" rows 1-10. 1: three files and 20 names. 2: `test_gate_needs_all_jobs`, `test_no_workflow_path_filter`. 3: `test_gate_results`, `test_changed_paths`. 4: `test_workflow_basics`, deploy rule. 5: `test_changes_job_name`. 6: `test_job_names_unique`. 7: import rules and `backend-static` step. 8: `test_move_has_no_path_skip`, PR 2 as follow-up (D1). 9: three branch_rules tests, live output as owner step (D1). 10: the three existing checks |
| `git grep -n 'ci\.yml'` against the reference table | match, no unlisted hit | 11 hits in 7 files: `test_check_no_litellm.py:70`, `docs/ci.md:3`, `docs/repo-layout.md:20`, `check_no_litellm.sh:10,15`, `check_pg_major.sh:11,20`, `test_check_pg_major.py:41`, `test_ci_workflow.py:1,17,34`. A wider grep (`workflow_run`, `name: CI`) adds only `ci.yml:1` and the step name at `ci.yml:92` |
| 7 jobs: lines, services, destination | match | job keys at `ci.yml:32,97,128,240,272,304,325`, file has 346 lines; services only in `backend-integration` (postgres `pgvector/pgvector:0.8.5-pg17`, kafka `apache/kafka:4.4.0`) |
| 7 jobs: env keys | match | top-level env 18-29; job env at 37, 100, 172, 245, teardown step 263; static and unit and compose keys as in the file; version and SHA values in split-map equal `ci.yml:21-29` |
| Pins | match | checkout v4.2.2 at `ci.yml:52`, setup-python v5.6.0 at `:55` |
| 20 test names and lines | match | `def test_` at 39,43,48,51,55,58,62,68,77,82,85,99,102,119,127,141,145,161,164,173; `job_block` regex at line 32 as described |
| `epic-flow.yml` / `pr-ticket.yml` against `test_workflow_basics` | confirmed | epic-flow: `actions/checkout@v4` line 25, permissions 17, concurrency present, timeout 5. pr-ticket: write permissions 11-13, no concurrency, timeout 2, no `uses` |
| `test_job_names_unique` | confirmed | names are the 7 job ids, `flow`, `ticket-title`; no job-level `name:` |
| Imports to and from `src/api`, `src/retrieval` | match | own grep: into api only `main.py:117`; into retrieval only `embeddings.py:22`, `gate.py:18`, `rerank.py:12,13`, `retriever.py:20`; out: `probes.py:13-15`, `embeddings.py:21`, `gate.py:17`, `generations.py:23`, `rerank.py:11`, `retriever.py:18,19`. No relative, `importlib` or `TYPE_CHECKING` hit |
| Protection `master` | match | fresh GET: `strict: false`, the 8 contexts, all `enabled` flags false, no `required_pull_request_reviews`, no `restrictions` |
| Protection `main`, rulesets, repo | match | `main` 404 "Branch not protected"; rulesets `[]`; public, default `main`, auto-merge and delete-branch on |
| PUT fields and quotes | match | docs page fetched: the 4 required fields, `strict` and `contexts` required inside the object, `restrictions.users/teams`; every quoted sentence found verbatim |
| Arch quotes (14.3.1 points 2-8, 14.5a, 17.2, 16.4 step 15) | verbatim, none from a superseded section | files read; 14.12 "Superseded" not cited |
| Callers and guards | complete | `check_no_litellm.sh` allowlist and its test, `check_pg_major.sh` default, `test_no_dev_extra` pycache trap, `job_block` over-run; no open PR on the repo |
| Dependencies | none | `depends_on: []` |
| Unverified items | marks and fallbacks kept | check-name rule, 0-approval push block, PUT not run |
| Decisions | each has an answer and reason | research.md "Decisions" 1-9 |

## Notes for the planner (not failures)
- `origin/main` holds only the old `ci.yml`, `eval-gate.yml`, `epic-flow.yml`, `pr-ticket.yml`. After `branch_rules.py` runs, a PR into `main` whose merge result lacks the three new files can never report the gates, and `enforce_admins: true` leaves no bypass. Put this in the owner follow-up and `docs/ci.md`. `research/branch-protection.md` says it; `research.md` does not.
- Arch 14.3.1 point 8 also says `index.yml` and `eval-run.yml` call no deploy file. The ticket criterion does not ask for it; one more bad sample in `test_deploy_files_call_no_ingest_or_eval` would cover it.
- In the "Present files" table, `23` and `18` are line numbers; the timeouts are 5 and 2 minutes.

## Missing
none
