FAIL

# Recheck: E9 files and moves.md (step replan-fix)

Counts: every accepted finding is closed (34 table rows closed, 0 open, 0 wrong). FAIL is for new defects only: 0 blocker, 2 fix, 6 nit.
C = `context/finadvisor/`. `T<n>` = `C/epic/E9-end-to-end-demo/tickets/E9-T<n>-*.md`. I did not write these tickets.

## Accepted findings

| id (report + row) | file:line | closed / open / wrong | evidence quote |
|---|---|---|---|
| E9 blocker 1: T5 drill inputs | T5:24, :34, :35, :54, :55 | closed | "The drills dispatch `deploy-demo.yml` (inputs `env_id`, `manifest`, `scope`, `frontend_sha`"; step 8 uses the `env-up` run with `<d4>` (Update 19:25 item 4); no "Merge a small commit" left |
| E9 blocker 2: T6 step 7 | T6:32 | closed | "`gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=current -f scope=spa -f frontend_sha=<other sha>`" |
| E9 blocker 3: T7 AC5 | T7:53 | closed | "refuse_prod(sys.argv[1], ...)" plus "`test_env_down_stops_in_prod` passes"; signature matches E7-T13:34, test exists in E8-T10:37 |
| E9 fix: T1 coverage data | T1:28 | closed | "`COVERAGE_FILE=.coverage.unit PYTEST_ADDOPTS=--cov make test-unit`" |
| E9 fix: T1 all tests | T1:26-27 | closed | "`pytest warehouse/dbt/tests tests/test_slo_check.py tests/load`"; "`check_langfuse_tracer.sh`" (depends_on gap: nit N5) |
| E9 fix: classic protection fallback | T2:27, :45; T3:30, :52 | closed | "use the classic fallback of E7-T4"; "ruleset (or branch protection)" |
| E9 fix: T2 index corpus (= moves D11) | T2:49 | closed | "`-f env_id=<id> -f corpus=skeleton`" |
| E9 fix: langfuse-sync by hand (ruling) | T7:35, :69; E8-T23:25, :41 | closed | "`gh workflow run langfuse-sync.yml`"; "`workflow_dispatch` runs the sync, then `--check` (ASSUMPTION)" and `test_workflow_triggers` checks it |
| E9 fix: weekly-digest before AC13 | T7:31 | closed | "Then `gh workflow run weekly-digest.yml` (AC13)." |
| E9 fix: T11 bad run id and AC6 | T11:30, :47 | closed | AC6 "`test_rollback_at_spa` passes on the deployed sha"; step 6 has no frontend part |
| E9 fix: T10 load_step order | T10:28, :46 | closed | "after step 3, PR 1b sets `load_step=L2`" (the ruled text; it makes new defect N1) |
| E9 nit: T5 step 1 corpus | T5:27 | closed | "-f env_id=<d1> -f corpus=skeleton -f fail_at=index" |
| E9 nit: T5 AC15 | T5:60 | closed | "run one such deploy even if the env already has two" |
| E9 nit: depends_on T1, T4, T7 | T1:8, T4:8, T7:8 | closed | E2-T4, E2-T7, E3-T12, E4-T10, E5-T1, E6-T2; E5-T3/T5/T7/T10; E4-T11, E8-T14/T17/T18; all lower than the ticket (script) |
| E9 nit: rerank gate row | T4:50 | closed | "15 rerank candidates within 2 points of 30 with failures <= 0.3%" |
| E9 nit: T9 deletion protection, ESTIMATE | T9:22, :31; T10:22 | closed | "turns off deletion protection and deletes"; "(ESTIMATE)" twice |
| E9 new: seed name | T1:29; E4-T10:21 | closed | "`python -m src.seed` (ASSUMPTION)" in both |
| E9 new: cited answer / E2E_QUESTION (as replaced by rulings 19:25 item 2) | T1:29; E3-T13:29; E3-T12:32; E4-T10:21 | closed | `E2E_QUESTION`, `MOCK_LOGIN_TENANT_ID`, `MOCK_LOGIN_SUB`, `llm_egress_ack` true |
| E9 new: arch 14.5 row 1f | C/arch/deep-dive/14-delivery-workflows.md row 1f | closed | "`manifest`, `scope`; `frontend_sha` (frontend side)" |
| E9 new: live-run pointers | E2-T13:62, E2-T14:38, E2-T16:39, E3-T11:41, E4-T7:34, E4-T10:27, E6-T5:27, E7-T5:39 | closed | "Live run: E9-T3" / "E9-T1" / "none (tests of this ticket)" |
| moves D1: tenant budget | T3:31, :55; C/epic/E8-observability/epic.md:65 | closed | step 7b and AC14; epic "E9-T3 AC14" (cache risk: nit N3) |
| moves D2: unit counter | T3:29, :31, :54 | closed | AC13 "read in step 7b is at or above the count read after the `env-down` of step 6" (IAM: N2) |
| moves D3 (= part-E8 row, AC23) | T7:71 | closed | "lists exactly the 14 alarms of E8-T16 and no `fa-llm-spend`" |
| moves D4: mtd | T3:29, :50 | closed | export run-task, then `export --key` and `mtd --key`; both options exist in E2-T13:50, :52 (the writer's open point is solved) |
| moves D5 (wins over part-E8 AC2 wording) | T3:43 | closed | searches `api` and `kong` log groups for questions, a policy phrase and an answer phrase |
| moves D6: grep -r | T1:45 | closed | "`grep -rilE 'authorization|api-key'`" |
| moves D7: one generation per call | T3:43 | closed | "one plugin generation per `/llm/*` call of the turn and none from the `api` SDK" |
| moves D8: contract quarantine | T4:56 | closed | "count with stage `contract` is recorded" |
| moves D9: failed upload | T4:52 | closed | "(workflow contract tests; not forced live)" |
| moves D10 | moves.md row moves-e8-w3#13 | closed | "E9-T10 | AC1; AC2; AC3" |
| moves D12 | C/epic/E2-llm-gateway/epic.md:92 | closed | "(live run: E9-T4, latency and evaluation)" |
| E2 row: T1 job name | T1:28 | closed | "`backend-coverage` combines them" |
| E3 row: mock user in E9-T1 | T1:29 | closed | tenant `...011`, sub `seed-firm-1-user-3`; match E4-T10:21 |
| E3 ruling 1: mock login URL | T1:29 | closed | "The mock login is at `http://localhost:9100`." |

(Rows that fix the same text are merged; one row can cover several report rows.) The E4-E6, E7a and E7b reports have no further row that changes an E9 file.

Criterion references: `C/epic` E0-E8 and `C/arch` name an E9 criterion only as E9-T3 AC13 and AC14 (E8 epic.md:65); both exist and fit. Every AC number of moves.md exists in its ticket (script); AC numbers run 1..n in all 11 tickets.

Live checks: the rows of moves.md still point to criteria that exist; the changed ones (T7 AC5, T11) are the ruled changes. D1 to D3 are not rows of moves.md (the merged verdict asked to add them; rulings.md is silent; their criteria are in E9, so nothing is lost).

## New defects

| severity | file:line | defect | evidence | exact text change |
|---|---|---|---|---|
| fix (N1) | T10:28 (AC4 T10:46) | PR 1b now deploys L2 after the load test, and no step puts load on it before step 5 reverts. "the service scales out on it" cannot be shown. The old "same PR pair" text had L2 under the step 3 load. | T10:27-30; E8-T24:28 "`run.py` ... must support a check ... set by its own PR 1b after the L1 test" | In step 4 "check the task sizes of 07 and the `open_streams` target" -> "run `python tests/load/run.py` again with the stub still on (flags as the runbook gives them for the 2 vCPU check), check the task sizes of 07 and the `open_streams` target" |
| fix (N2) | T3:54 (AC13); C/epic/E7-infra-and-delivery/tickets/E7-T7-*.md:44 | AC13 reads `langfuse-units/<YYYY-MM>.json`, but the ledger import role may write only `ledger/*`. The export of E8-T6 would get AccessDenied (and `env-down` would stop). Older than this fix round; the new AC13 depends on it. | E7-T7:44 "ledger import: get and put on `ledger/*`"; E8-T6:22 writes `langfuse-units/`; E8-T6 names no IAM or Terraform change | E7-T7:44 "get and put on `ledger/*` of the persist bucket" -> "get and put on `ledger/*` and `langfuse-units/*` of the persist bucket"; in the `test_iam_least_privilege` criterion (E7-T7:62) "can get and put `ledger/*`" -> "can get and put `ledger/*` and `langfuse-units/*`" |
| nit (N3) | T3:31 | AC14 fails if the first firm's question is already cached: a refused `reserve` still returns the cached answer. | E2-T11:115 "a refused `reserve` gives the cached answer if there is one" | "Ask one question as a user of the first firm" -> "Ask one question not asked before in this env as a user of the first firm" |
| nit (N4) | T3:29, :31 | `<id>` in step 7b can be read as the first env, which step 6 already destroyed. | T3:24, :29 "with a new env id" | :29 "with a new env id" -> "with a new env id `<id2>`"; :31 "`env-down.yml -f env_id=<id>" -> "`env-down.yml -f env_id=<id2>" |
| nit (N5) | T1:8 | The new test commands use outputs of tickets not in `depends_on` (epic order still builds them first). | T1:26-27 run `warehouse/dbt/tests`, `tests/test_slo_check.py`, `tests/load`, `test_render.py`, `check_langfuse_tracer.sh` | add `"E2-T15", "E4-T9", "E8-T4", "E8-T24"` to `depends_on` |
| nit (N6) | T5:30 vs :60 | Step 4 deploys only "if it has only one deploy"; AC15 wants one deploy even with two. | both lines | "4. On `<env>`: deploy twice with ... if it has only one deploy." -> "4. On `<env>`: run `gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=current -f scope=all` once (AC15), and once more if the env then has only one deploy." |
| nit (N7) | T5:34 | "on a newer master sha": nothing says what to do if `master` has not moved; then AC9 "the new digests run" may not show. | the ruled text replaced the "merge a commit" sentence | after "on a newer master sha" add " (if `master` has not moved since `<env>` was deployed, merge a commit first)" |
| nit (N8, older than this round) | T11:28 | Offers `deploy-frontend.yml` for a prod rollback; the approved prod caller is `deploy-prod` and `deploy-frontend.yml` has no `env` input in any ticket. | E8-T18:22; E7-T14:32, E7-T22 item 2 | delete " (or `deploy-frontend.yml`, 17.11)" |


## Tickets read in full
E9-T1, E9-T2, E9-T3, E9-T4, E9-T5, E9-T6, E9-T7, E9-T8, E9-T9, E9-T10, E9-T11 (all 11), and E9 epic.md.

## Not checked
- Owner tickets (E2 to E8) only by search, not in full. No web, AWS or GitHub.
- `links.py` not run. `check_plan.py` run: its two FAIL items are outside E9 (E3-T1 `branch` and `pr` differ from 1d753c1: they are now empty, please look; 4 "live words" lines in E2, E3, E5, E7 criteria).
- moves.md was checked for pointers and criterion numbers, not row text against source tickets again.
