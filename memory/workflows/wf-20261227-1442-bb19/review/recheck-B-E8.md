FAIL

# Recheck B-E8: corrections to the E8 files

All 24 accepted rows below are closed. FAIL is for one new `fix` defect (N1). Paths: `E8/` = `context/finadvisor/epic/E8-observability/`, `T<n>` = `E8/tickets/E8-T<n>-*.md`. Line numbers are from the files now.

| id (report + row) | file:line | closed / open / wrong | evidence quote |
|---|---|---|---|
| part-E8 1 (epic.md part; AC23 itself is E9) | E8/epic.md:68 | closed | "The metric names and alarms on prod, and the refusal of the prod account id: E9-T7." (E9-T7:71 AC23 and :53 AC5 exist) |
| part-E8 2 (prod SPA zip) | T18:27,35,49; T9:27,29,42,45 | closed | "copy it from the demo bootstrap bucket and stop before any upload"; "a bucket policy on the demo bootstrap bucket" (live apply: see N1) |
| part-E8 3 (saved log query; ruling E3.4) | T3:8,26,46 | closed | `depends_on: ["E3-T11", ...]`; "one log widget (the saved log query of 17.12)"; `test_client_events_query` |
| part-E8 4 (kind job, option A) | T25:23-24,34,40 | closed | "its own workflow `.github/workflows/k8s-kind.yml`"; "not a required check and no gate needs it" (agrees with 14-delivery-workflows.md:46) |
| part-E8 5 (guard) | T10:22 | closed | "The guard is built ... in E7-T13; calls in E7-T14, E7-T17, E7-T20" (checked in those tickets) |
| part-E8 6 (open_streams owner) | T15:36 | closed | "the load test E9-T10 sets the final value" |
| part-E8 7 (T22 depends_on) | T22:8 | closed | `"E8-T15", "E8-T20"` |
| part-E8 8 (T2 depends_on) | T2:8 | closed | `["E8-T1", "E2-T15", "E7-T11"]` |
| part-E8 9 (runbook images section) | T20:34,54 | closed | "Images: keep the section that E8-T17 wrote"; "(the images section of E8-T17 included)" |
| part-E8 10 (epic exit lines; E9-T3 AC2 is E9) | E8/epic.md:60,65 | closed | "`fa-llm-spend` has threshold 20 (E8-T4)."; the moved-to-CI text is replaced by ruling Update 19:25 point 3 |
| part-E8 11 (frontend_sha) | T18:22,40 | closed | "inputs `manifest`, `scope` and `frontend_sha`" |
| part-E8 12 (WAF rule count) | T14:41 | closed | "4 rules: the 3 of E7-T12 and the rate rule" (E7-T12:25 "3 rules") |
| part-E8 13 (nit, test users) | T24:24 | closed | "the operator creates them once with `ops-prod` `tenant-create` and `user-create`, E8-T20" |
| part-E8 14 (nit, live run) | T24:26 | closed | "Live run: E9-T10." |
| part-E8 15 (nit, README test) | T25:41 | closed | "(command in the PR) ... (`tests/ci/test_k8s.py::test_base_shape`)" |
| part-E8 16 (nit, smoke login) | T21:29 | closed | "as E8-T18 item 5: admin-initiated auth with operator credentials" |
| part-E8 17 (nit, plan JSON) | E8/epic.md:57 | closed | "The tests show:" |
| part-E8 18 (nit, T18 depends_on) | T18:8 | closed | `"E7-T21"` present |
| part-E4-E6 E5-T12 (ruling E4-E6.3) | T5:8,25,36,41 | closed | `["E0-T8", "E5-T12"]`; "Supply the counter of 09.3 to it"; `test_online_sampler_wired` (E5-T12:22,35 ask `unit_budget_ok()`) |
| part-E9 T7:35, E8-T23 item 4 (ruling 7) | T23:25,32,41 | closed | "`workflow_dispatch` runs the sync, then `--check` (ASSUMPTION)."; E9-T7:35 uses `gh workflow run langfuse-sync.yml` |
| part-E9 T10 load_step order, E8-T24 side | T24:25,28,51 | closed | "PR 1, PR 1b for `load_step`, PR 2 that reverts both"; agrees with E9-T10:28,46 |
| part-moves D1 (live, ruling 3) | E8/epic.md:65; E9-T3:55 | closed | "other tenants are not affected: E9-T3 AC14"; AC14 is the budget check |
| part-moves D2 (epic pointer) | E8/epic.md:65; E9-T3:54 | closed | "persists across an env-down/up cycle: E9-T3 AC13"; AC13 is the unit counter |
| part-moves D3 (epic pointer) | E8/epic.md:68; E9-T7:71 | closed | AC23 lists the 14 alarms and the metric names |

part-E3 row "E3-T11:40 (owner E8-T3)" is superseded by ruling E3.4 (covered by part-E8 3). E3-T11:40 now says "the dashboard query (E8-T3)".

Other checks: every E8 `depends_on` is lower than its ticket; frontmatter parses; `depends_on` of the E8 tickets equals `plan.md`; no new E8 criterion needs a deployed AWS env; the new tests have names; no file in `epic/` still says "PR pair" or "two PRs" about the load test.

## New defects

| severity | file:line | defect | evidence | exact text change |
|---|---|---|---|---|
| fix (N1; the ECR half was there before, the correction added the bucket half) | T9:29,45; E9-T7:29 | No step applies the demo `bootstrap` after the prod account exists. So the live demo has no repo policy and no bucket policy for prod `prod-deploy`, and the image copy and the SPA zip copy of E9-T7 steps 5 to 8 are refused. The ticket also does not say where the demo stack gets the prod account id (`null` until E9-T7 step 3). | E9-T7:28 applies `profile=prod` only; the demo apply is E9-T2:26, before the prod account is opened; grep "repository policy" in E9: no hit; E7-T13:34 `prod_account_id: null` | T9:29, add at the end of item 5: " The role ARN uses `prod_account_id` of `infra/accounts.json`; while it is `null`, neither policy statement is made (ASSUMPTION). E9-T7 step 3 applies the demo stack after the id is committed." T9:45, add before the test name: "; both only with a test copy that holds a 12-digit id, none with `null`". T9:8: `["E7-T3"]` -> `["E7-T3", "E7-T13"]` (and the `plan.md` row). E9-T7:29, add at the end of step 3: " After the merge, from a laptop with demo credentials: `terraform -chdir=terraform/bootstrap apply` with `profile=demo` (the repository policy and the bucket policy of E8-T9 item 5); keep the plan in the PR." |
| nit (N2) | T24:8 | Item 3 now uses `ops-prod` (E8-T20) directly; E8-T20 is only a transitive dependency (through E8-T21). | T24:24; T21:8 has E8-T20 | Add `"E8-T20"` to `depends_on` (and the `plan.md` row). |
| nit (N3) | T18:27 | "copy it from the demo bootstrap bucket": the ticket does not say how the prod job knows that bucket name. | T18:27; no name or variable in E8-T9 or E8-T18 | After "from the demo bootstrap bucket" add " (name from the GitHub variable `DEMO_BUCKET` of environment `prod`, ASSUMPTION)". |

## Not checked
- E9 files: opened only where an E8 file points to them (E9-T3, T7, T10). Their own rows belong to the other checker. E7 and arch rows too.
- That AWS refuses a resource policy naming a role that does not exist: not looked up (no web). N1 holds without it, because no step applies the demo policies.
- E8-T1, T4, T6, T7, T8, T11, T12, T13, T16, T17, T19: no accepted finding and no change; not reread.
- `check_plan.py` and `links.py` were not run.
