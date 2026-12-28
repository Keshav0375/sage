FAIL

# E9 independent check (E9-T1..T11, epic.md)

Counts: 3 blocker, 7 fix, 5 nit. Paths are under `context/finadvisor/epic/`. "T5:34" = line 34 of `E9-end-to-end-demo/tickets/E9-T5-*.md`. Owner tickets: `E<n>-*/tickets/E<n>-T<m>-*.md`.

| severity | ticket file:line | defect | evidence | exact text change |
|---|---|---|---|---|
| blocker | E9-T5:24, :34, :35, :54, :55 | Steps 8 and 9 use inputs that no owner ticket builds: `env_id` and `digests` on `deploy-backend.yml`, `env_id` on `deploy-frontend.yml`. | E7-T21:36 (`deploy-backend.yml` "passes scope"; `env-up` passes `env`, `manifest`, `scope`); E7-T22:23 (`deploy-frontend.yml` "takes `frontend_sha`"); E7-T14:32 (input `frontend_sha` only). `digests` is only in arch 14:117. | :24 old "`deploy-backend.yml` and `deploy-frontend.yml` take `digests` and `frontend_sha` (14.5 row 1f); `env_id` is also passed (ASSUMPTION). `manifest` belongs to `deploy-demo.yml` and `deploy-prod.yml`." -> "The drills dispatch `deploy-demo.yml` (inputs `env_id`, `manifest`, `scope`, `frontend_sha`; E7-T21, E7-T22); it calls `deploy-backend.yml` or `deploy-frontend.yml`." :34 -> "8. Backend alone: note the present manifest version id, then `gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=new:<run id whose `_build.yml` part built a newer master sha> -f scope=backend`. To roll back, run it with `-f manifest=<noted version id> -f scope=backend` (AC9)." :35 first two sentences -> "9. Frontend alone: `gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=current -f scope=spa -f frontend_sha=<newer master sha>`, then the same with `-f frontend_sha=<previous sha>`." AC9 "Given `deploy-backend.yml` alone" -> "Given `deploy-demo` with `scope=backend` (`deploy-backend.yml` alone)"; AC10 "Given `deploy-frontend.yml` alone" -> "Given `deploy-demo` with `scope=spa` (`deploy-frontend.yml` alone)". A `_build.yml` run has no dispatch of its own (E7-T13:30, `_` files are `workflow_call`), so the newer build comes from an `env-up` run, as in step 1. Arch 14 row 1f should be corrected too. |
| blocker | E9-T6:32 | Step 7 uses `deploy-frontend.yml -f env_id=...`, an input no owner builds. | As above (E7-T22:23, E7-T14:32). | old "`gh workflow run deploy-frontend.yml -f env_id=<env> -f frontend_sha=<other sha>`, then the same command with `-f frontend_sha=<previous sha>`" -> "`gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=current -f scope=spa -f frontend_sha=<other sha>`, then the same command with `-f frontend_sha=<previous sha>`" |
| blocker | E9-T7:53 (AC5) | "`env-down` dispatched with prod credentials" cannot be run: `env-down.yml` takes its role from the demo setup, has no credential input, the prod account has no `env-admin`, and no step of E9-T7 does it. | E7-T17:31 (inputs `env_id`, `force`, `skip_ledger_export`; `env-admin` role); E8-T10:19 ("a separate AWS account without destroy tools"). Moved from E8-T10 (moves.md:77). | old "AC5: `env-down` dispatched with prod credentials stops at the guard with a non-zero exit and deletes nothing (output in the PR)." -> "AC5: from the laptop with prod credentials, `scripts/infra/guard.py::refuse_prod` with the id of `aws sts get-caller-identity` (the first step of `env-down.yml`) exits non-zero; `tests/infra/test_guard.py::test_env_down_stops_in_prod` is green (output in the PR)." NEEDS A DECISION: this is weaker than a real dispatch. |
| fix | E9-T1:28, :41 | Step 3 cannot produce the coverage data: `make test-unit` / `test-integration` write no `.coverage.unit` / `.coverage.integration`, and the job is `backend-coverage`, not `coverage`. | E2-T3:23-24 (CI jobs set `COVERAGE_FILE` and `--cov`; job `backend-coverage`); FinAdvisor `Makefile`:41-42 (`$(PYTEST) -m "not integration" -q`, no `--cov`). | old "on the data of step 1 (the `.coverage.unit` and `.coverage.integration` files, as the `coverage` job of `ci-backend.yml` makes them)" -> "on the data of step 1: run the two make targets of step 1 as `COVERAGE_FILE=.coverage.unit PYTEST_ADDOPTS=--cov make test-unit` and `COVERAGE_FILE=.coverage.integration PYTEST_ADDOPTS=--cov make test-integration` (as `backend-unit` and `backend-integration` of `ci-backend.yml` do, E2-T3; `backend-coverage` combines them)" |
| fix | E9-T1:26, :40 | "All tests" omits test sets that E2 to E8 built and that neither make target nor the listed commands run. | E4-T9:49 (`pytest warehouse/dbt/tests`); E8-T4:40 (`tests/test_slo_check.py`); E8-T24 (`tests/load/test_stub_openai.py`, `test_run.py`, on the compose stack); E2-T15:50, :73 (`tests/kong/test_render.py`, `check_langfuse_tracer.sh`). | In step 1 after "`python3 -m unittest discover -s tests/ci`," add "`pytest warehouse/dbt/tests tests/test_slo_check.py tests/load` (`tests/load` with the compose stack up), `python -m unittest tests/kong/test_render.py`,"; in step 2 add "`bash tests/kong/check_langfuse_tracer.sh`,". |
| fix | E9-T2:27, :45 (also E9-T3:51) | AC2 demands an active ruleset. The owner allows a classic branch protection fallback (rulesets on a private repo need a paid plan), so AC2 cannot be met in that case. | E7-T4:24 ("Fallback: classic branch protection ... One variable selects the kind"). | :45 old "the ruleset is active and the old branch protection is gone." -> "the ruleset is active and the old branch protection is gone, or, with the classic fallback of E7-T4, the branch protection is imported with administrators enforced (the PR says which)." :27 old "If GitHub refuses the ruleset or" -> "If GitHub refuses the ruleset, use the classic fallback of E7-T4; if it refuses". T3 step 7 and AC11 "ruleset" -> "ruleset (or branch protection)". |
| fix | E9-T2:49 (AC6) | Second `index.yml` run has no `corpus`; the owner gives it no default. | E7-T13:33 (inputs `env_id` and `corpus`). | old "`gh workflow run index.yml -f env_id=<id>`" -> "`gh workflow run index.yml -f env_id=<id> -f corpus=skeleton`" |
| fix | E9-T7:35, :69 (AC21) | `langfuse-sync.yml` cannot be started by hand: its triggers are a merge under `observability/langfuse/**` (sync) and a weekly `--check`. | E8-T23:25. | :35 old "the Langfuse sync of the prod project (`langfuse-sync.yml`, E8-T23, `prod` approval)" -> "the Langfuse sync of the prod project (`python scripts/ops/langfuse_sync.py`, then `--check`, from the laptop with the prod host and keys, as E9-T3 step 4)"; AC21 "(run link in the PR)" -> "(output in the PR)". NEEDS A DECISION if the run must go through the approved job: then E8-T23 must add `workflow_dispatch`. |
| fix | E9-T7:35, :61 (AC13) | AC13 wants a `weekly-digest` dispatch after step 5 (only `jobs` definitions exist); the steps run it only after step 7. | T7:61 against T7:35. | Step 5: append " Then `gh workflow run weekly-digest.yml` (AC13)." |
| fix | E9-T11:30, :47 (AC6) | No step says how to make a bad frontend build. The `spa` smoke points are about headers, `index.html`, `config.json`, a missing asset and a 401, so an ordinary broken build can pass them. The bad backend run id also has no recipe here. | E7-T22 item 7 (five points); E9-T5:27 (recipe for the bad `api` image only). | :30 old "`-f manifest=new:<run id of the bad _build.yml run> -f scope=backend`" -> "`-f manifest=new:<run id of a drill-branch `env-up`, made as in E9-T5 step 1> -f scope=backend`". For the frontend NEEDS A DECISION: name the change on the drill branch that fails one of the five points (for example a build with no `index.html` is refused earlier, so it does not do), or prove AC6 with `tests/infra/test_deploy.py::test_rollback_at_spa`. |
| fix | E9-T10:28 | "in the same PR pair" puts `load_step=L2` into PR 1, so the L1 pass test of step 3 (AC1) would run on L2 sizes; no apply command is given for step 4. | T10 steps 2-4; E8-T24 item 7 (same words, no order). | NEEDS A DECISION: either a second PR 1b (`load_step=L2`, `deploy-prod -f manifest=current -f scope=backend`) after step 3, reverted by PR 2, or state that the L1 test runs on L2 sizes. |
| nit | E9-T5:27 | Step 1 `env-up` has no `corpus`; steps 2 and 3 have it. | E7-T14:30. | old "-f env_id=<d1> -f fail_at=index" -> "-f env_id=<d1> -f corpus=skeleton -f fail_at=index" |
| nit | E9-T5:60 (AC15) | Step 5 is the bad-image run, and step 4 runs only if there is one deploy, so AC15 may have no good `scope=all` run. | T5 steps 4, 5. | old "(step 4 or 5, a good run)" -> "(step 4, a good run; run one such deploy even if the env already has two)" |
| nit | E9-T1:8, E9-T4:8, E9-T7:8 | `depends_on` omits tickets whose output is used directly (the epic order still builds them first). | T1 uses E2-T4, E2-T7, E3-T12, E4-T10, E5-T1, E6-T2; T4 uses E5-T3 (golden-gen), E5-T5/T7 (mirror), E5-T10 (ladder); T7 uses E4-T11, E8-T14, E8-T17, E8-T18. | Add those keys to each list, and the same in the `plan.md` rows. |
| nit | E9-T4:50 (AC4) | The list of 13.6 gate rows omits the rerank row that the gate has. | arch 13:89; E7-T19 first bullet. | old "judge TPR/TNR >= 0.8 when a judge metric gates," -> "judge TPR/TNR >= 0.8 when a judge metric gates, 15 rerank candidates within 2 points of 30 with failures <= 0.3%," |
| nit | E9-T9:31 and :22, E9-T10:22 | T9 step 7 deletes an old instance that E8-T12 makes with `deletion_protection=true`, without saying to turn it off. Two cost figures say "same source" without ESTIMATE. | E8-T12:32; T9:22 "$94.17 a month", T10:22 "$0.079 per task hour". | :31 "deletes the old instance by hand" -> "turns off deletion protection and deletes the old instance by hand"; add "(ESTIMATE)" after both figures. |

## Extra points

### a. E9 runs only what E2 to E8 built: NO (rows marked "no")
No new script, workflow or code is written in E9. Report files, spike notes, cassettes and PR edits only.

| item | E9 file:line | owner ticket:line | match |
|---|---|---|---|
| `make test-unit`/`test-integration`, then `coverage_gate.sh` on their data | T1:26,28 | E2-T3:23-24 | no (no coverage data; job name) |
| `check_kong.sh`, `check_compose.sh`, `check_frontend.sh` | T1:27 | E2-T4, E3-T12 | yes |
| `E2E_BASE_URL/USERNAME/PASSWORD`, `local-auth` | T1 step 4 | E3-T13:29, E3-T12:32 | yes |
| `src.ingest run --source firms`; `synthetic_firms --out` | T1 steps 4,5 | E4-T10:21 | yes |
| seven `openai_*` cassettes, `REPLAY_RECORD=1` | T1 step 6 | E2-T7:46; `tests/helpers/http_replay.py`:10 | yes |
| `eval run --suite smoke --target local --llm-mode record` | T1 step 7 | E5-T1:22 | yes |
| `env-up.yml` `env_id`, `corpus`, `eval_suite`, `llm_mode`, `keep_on_fail`, `fail_at`, `ttl_hours` | T2:28, T4 step 2, T5 steps 1-3 | E7-T14:30 | yes |
| `env-down.yml -f env_id` | T2, T3, T5, T6 | E7-T17:31 | yes |
| `index.yml -f env_id [-f corpus]` | T2:49, T4 step 8 | E7-T13:33 | no at T2:49 |
| `_smoke.yml`, eight checks, `env-report.json` | T2 | E7-T23:22, E7-T14 | yes |
| `bootstrap.yml`, `drift.yml` | T3:30 | E7-T3:32, E7-T4:30 | yes |
| `langfuse_sync.py [--check]` | T3 step 4 | E8-T23:23 | yes |
| `ledger_export mtd` | T3 step 6 | E2-T13:52 | yes |
| `eval-run.yml` `env_id`, `suite`, `budget_usd`, `llm_mode` | T4 steps 3,4 | E7-T19:23 | yes |
| `report.yml -f env_id` | T4 step 10 | E7-T19:25 | yes |
| `golden-gen.yml` `n_candidates`, `budget_usd` | T4 step 5 | E5-T3:16 ff | yes |
| `mirror_eval_data.py`, `slo_check.py` | T4 steps 6,9 | E5-T5:19, E8-T4:33 | yes |
| `ttl-reaper.yml` | T5 AC3 | E7-T20:24 | yes |
| `deploy-demo.yml` `env_id`, `manifest`, `scope`, `frontend_sha` | T5, T11:30 | E7-T21:33, E7-T22:25 | yes |
| `deploy-backend.yml -f env_id -f digests` | T5:34 | E7-T21:36 | no |
| `deploy-frontend.yml -f env_id -f frontend_sha` | T5:35, T6:32 | E7-T22:23 | no (`env_id`) |
| `reindex-drill.yml`, `erasure-drill.yml -f env_id` | T5 steps 10,11 | E7-T25:28,30 | yes |
| `infra-prod.yml` (`cutover=true`) | T7 step 4, T8 step 1 | E8-T14:22, E8-T21:24 | yes |
| `deploy-prod.yml` `manifest`, `scope` | T7, T8, T9, T11 | E8-T18:22 | yes |
| `ops-prod.yml` `tenant-create`, `user-create`, `ingest` (`fixture`), `restore` (`mode`, `switch`, `restore_time`, `tenant`, `doc_key`) | T7 step 6, T9 | E8-T20:22, E8-T22:22 | yes (owners give names loosely; T9 says so) |
| `edge_test.py <domain> [--waf]` | T8 step 5 | E8-T21:29 | yes |
| `weekly-digest.yml` | T7 step 9 | E8-T19:24 | yes (timing defect above) |
| `langfuse-sync.yml` by hand | T7 step 9 | E8-T23:25 | no |
| `env-down.yml` with prod credentials | T7 AC5 | E7-T17:31 | no |
| `tests/load/run.py`, `launch-gate.md` | T10, T11 | E8-T24:24 | yes (flags left to runbook) |

### b. Demo does not depend on production tickets: PASS
No E9-T1..T6 `depends_on` or step uses E9-T7..T11; T2, T3 name them only as out of scope. Note: T1 depends on E4-T11 and E8-T23, which plan.md lists in the "Production code" phase row; they are code tickets, not E9 production tickets, so this is allowed.

### c. Costs marked ESTIMATE: PASS with one nit
T1-T3 give no figure for their AWS/OpenAI costs. Unmarked "same source" figures at T9:22 and T10:22 (last table row). $28 and $20 in T6 are limits, not costs.

### d. `fail_at=index`: PASS
E9-T5 and owners E7-T14, E7-T17 use `index`. `50-ingest-index` appears only in the old-name table, arch 14:140. The E9-T2 file name still has `80-smoke` (a file name, and arch 14:145 allows the label).

### e. plan.md and README.md agree with E9: PASS
`epic/plan.md` and `epic/README.md` both exist and were used. All 11 plan.md rows match key, title, size and `depends_on` (script check). Order, gate rows (phase 1 = T2, release gate = T4, restore/load/rollback = T9-T11), scope and the README count of 11 agree with epic.md.

## Read
Full: epic.md, E9-T1..T11, the decision file, all of E9.diff's removed lines. Owner tickets read in the sections that E9 uses.

## Not checked
- moves.md rows (another checker), GitHub issues and board, web facts (AWS, GitHub, Langfuse behaviour), prices against arch 02.
- Design files 14 to 17 were searched by section, not read in full.
- Whether `answer.spec.ts` against the local stack gets a cited answer (T1 AC4 loads only `--source firms`; the tenant of the `local-auth` seed user is not stated in E3-T12). Risk, not proven.
- The local command name of the E4-T10 seed (T1 step 4): `jobs seed` also calls Cognito (E7-T15), so it is not usable locally.
- Outside E9: E3-T11, E2-T14, E2-T16 say "Live run: E9-T3" but E9-T3 has no matching step (frontend monitoring, middleware).

## Rulings

Paths relative to `context/finadvisor/epic/`.

- **Blocker 1, E9-T5 steps 8 and 9: UPHELD (blocker).** Evidence: E9-T5:34-35; E7-T21 item 7 (`deploy-demo.yml` inputs `env_id`, `manifest`, `scope`) and item 10 (`deploy-backend.yml` is passed `env`, `manifest`, `scope`); E7-T22 items 1-2, 4 (`frontend_sha` on `deploy-demo.yml`); no ticket builds `digests` or `env_id` on the two side workflows; only `arch/deep-dive/14-delivery-workflows.md:117` says `digests`. The `deploy-demo.yml` replacement is correct for each input and still proves AC9/AC10: `scope=backend` calls only `deploy-backend.yml`, `scope=spa` only `deploy-frontend.yml`, a version id of `releases/<env>.json` is a valid `manifest`. Text: as in the report, with two changes. (a) `new:<run id>` is "the run id of `gh workflow run env-up.yml -f env_id=<d4> -f corpus=skeleton -f fail_at=index -f keep_on_fail=false` on a newer master sha". (b) Also replace E9-T5:24 as the report says.
- **Blocker 2, E9-T6 step 7: UPHELD (blocker).** Evidence: E9-T6:32 `-f env_id`; E7-T14 item 3 and E7-T22 item 2 give `deploy-frontend.yml` only `frontend_sha` by name. Report text accepted (E7-T22 lets `deploy-demo.yml` take `frontend_sha` with `scope=spa`).
- **Blocker 3, E9-T7 AC5: UPHELD (blocker). part-moves row 75 ("proves: yes") is wrong:** it matches the words only. `env-down.yml` takes role `env-admin` of the demo account and no credential input (E7-T17:31), so it cannot be dispatched with prod credentials. The guard order is already tested (E8-T10:37 `test_env_down_stops_in_prod`, E7-T17:56). The live part that remains is "the real prod id is refused". Text CHANGED to be runnable (signature E7-T13 item 6):
  "AC5: from the repository root with prod credentials, `python3 -c 'import json,sys; sys.path.insert(0,"scripts/infra"); from guard import refuse_prod; refuse_prod(sys.argv[1], json.load(open("infra/accounts.json"))["prod_account_id"])' "$(aws sts get-caller-identity --query Account --output text)"` exits non-zero, and `pytest tests/infra/test_guard.py::test_env_down_stops_in_prod` passes (both outputs in the PR)."
  No user decision: a real dispatch would need a prod role for a destroy workflow, which ADR-059 rules out.
- **T7 `langfuse-sync.yml` (NEEDS A DECISION): CHANGED (fix).** E8-T23 item 4 has only merge and weekly triggers. Smallest default keeps the keys in the `prod` environment instead of on the laptop: E8-T23 item 4, after "`--check` once a week." add "`workflow_dispatch` runs the sync, then `--check` (ASSUMPTION)." E9-T7:35 "(`langfuse-sync.yml`, E8-T23, `prod` approval)" -> "(`gh workflow run langfuse-sync.yml`, E8-T23, `prod` approval)". AC21 stays.
- **T11 bad frontend build (NEEDS A DECISION): UPHELD (fix), answered by E9-T5.** The five smoke points of E7-T22 item 7 test headers, config and routing, which come from the deploy, so no build change fails them reliably. E9-T5 AC11 already proves the automatic SPA rollback with `test_rollback_at_spa` (E7-T22:44). Default (keep the mark): AC6 -> "`pytest tests/infra/test_deploy.py::test_rollback_at_spa` passes on the deployed sha (ASSUMPTION: no live bad frontend build; the live frontend rollback is step 4) (output in the PR)."; E9-T11 step 6: delete ", then the same for the frontend with `-f scope=spa` and a bad frontend build". The report's backend run id text is accepted.
- **T10 `load_step` order (NEEDS A DECISION): UPHELD (fix), default given.** E8-T24 items 4 and 7 say "in the PR pair" and give no order. Default (keep the mark), replace step 4: "4. 2 vCPU check: after step 3, PR 1b sets `load_step=L2` in `terraform/app/` only; merge, `gh workflow run deploy-prod.yml -f manifest=current -f scope=backend`; check the task sizes of 07 and the `open_streams` target (60 per 2 vCPU task, 30 per process) with `API_WORKERS=2`; write the final value. PR 2 reverts PR 1 and PR 1b (ASSUMPTION)."
- **Not checked item, local seed command: CHANGED (nit).** E4-T10 item 3 does build a seed command under `backend/src/` that needs no Cognito (Cognito is added only in `jobs seed`, E7-T15). Only its module name is not written. E4-T10: name it (ASSUMPTION `python -m src.seed`); E9-T1 step 4 uses the same name.
- **Contradiction, pointers without a criterion vs "no lost check": REJECTED as a lost check; dangling pointers, nit.** The diffs of E2-T14, E2-T16, E3-T11 remove no live criterion.

New defects:

| severity | ticket file:line | defect | evidence | exact text change |
|---|---|---|---|---|
| fix | E9 E9-T1 step 4 and AC4; E4-T10:21; E3-T13:29 | A cited answer is not reachable as written. The `local-auth` user is in the one tenant of `frontend/mock-api/seed.sql`; that tenant has no budget (default 0 = passages only) and no documents (`--source firms` loads only the 3 firm tenants). The question of `answer.spec.ts` is written for the mock api. | E3-T12:32; E2-T13:24,57; E4-T10:45; E3-T13:23,29 | E4-T10:21 add: "Point the `local-auth` user (`frontend/mock-api/seed.sql` and the `custom:tenant_id` of `mock-login`) at the fixed id of the first firm, so its login has that firm's documents and budget (ASSUMPTION)." E3-T13:29 add: "In this mode the question is `E2E_QUESTION` (ASSUMPTION; default a question that the first firm's documents answer) and `no_script_injection` is skipped." |
| fix | arch/deep-dive/14-delivery-workflows.md:117 | Row 1f gives inputs `digests`, `frontend_sha`; the tickets build `manifest`, `scope`, `frontend_sha`. The design and the tickets disagree. | E7-T21 items 7, 10; E7-T22 items 1-2 | `digests, `frontend_sha`` -> ``manifest`, `scope`; `frontend_sha` (frontend side)` |
| nit | see next column | "Live run" pointers with no matching E9 criterion (no removed live check found behind them). E2 `epic.md:92` is D12 of part-moves; E8 `epic.md:64,65,67` are D1-D3, D5 there; not counted here. | E9-T1 to T3 steps and criteria | E2-T13:62 "E9-T2" -> "E9-T3" (AC9 holds the export/import). E4-T10:27 "E9-T2" -> "E9-T1". E2-T14:38, E2-T16:39, E3-T11:41, E4-T7:34, E7-T5:39, E6-T5:27 -> "Live run: none (tests of this ticket)". |

Count after rulings: 3 blocker, 9 fix (7 + 2 new), 7 nit (5 + 2 new: seed name, pointers). The T2:49 corpus fix is the same defect as D11 of part-moves and is counted here only. The other fix and nit rows were not ruled.

Checkers: E4-E6 a7c0582a67544bfd3; E9 a5363a2f187bb0c86; moves ac0cd30f28cdd8e25; ruling <ruling>.
