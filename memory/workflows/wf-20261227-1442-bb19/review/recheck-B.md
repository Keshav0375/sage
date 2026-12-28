FAIL

# Recheck B: corrections to E7, E8, E9, arch 14, arch 16, moves.md

Every accepted finding is closed: 95 closed (E7 37, E8 24, E9 34), 0 open, 0 wrong. A few findings that touch two epics are counted in both.
FAIL is only for 3 new `fix` defects. There are also 13 nits and no blocker.

| part | checker (researcher:skeptic, sonnet) | verdict | cost | evidence quotes |
|---|---|---|---|---|
| E7, arch 14, 16 | adba9a7229299309a | PASS | $0.838 | recheck-B-E7.md |
| E8 | a39e1744cccbaae5d | FAIL (N1) | $0.671 | recheck-B-E8.md |
| E9 (11 tickets and epic.md read in full), moves.md | aa064f9444b60f716 | FAIL (N1, N2) | $0.939 | recheck-B-E9.md |

The reviewer scope read the tickets behind the 3 fix defects again and confirms them. It changed the text of F2 (see there).

## New defects: fix (do these before publish)

| id | file:line | defect | evidence | exact text change |
|---|---|---|---|---|
| F1 | E8-T9:29, :45, :8; E9-T7:29 | No step applies the demo `bootstrap` after the prod account exists. So prod `prod-deploy` has no read right on the demo ECR repos and on `releases/spa/*`, and the image and zip copies of the first prod deploy are refused. (ECR half: older. Bucket half: this round.) | E9-T7:28 applies `profile=prod` only; E9-T7:29 only commits the id; E7-T13:34 `prod_account_id: null` | E8-T9:29, add at the end of item 5: " The role ARN uses `prod_account_id` of `infra/accounts.json`; while it is `null`, neither policy statement is made (ASSUMPTION). E9-T7 step 3 applies the demo stack after the id is committed." E8-T9:45, before the test name add: "; both only with a test copy that holds a 12-digit id, none with `null`". E8-T9:8 `["E7-T3"]` -> `["E7-T3", "E7-T13"]`. E9-T7:29, add at the end of step 3: " After the merge, from a laptop with demo credentials: `terraform -chdir=terraform/bootstrap apply` with `profile=demo` (the repository policy and the bucket policy of E8-T9 item 5); keep the plan in the PR." |
| F2 | E9-T10:28 (AC4 at :46) | PR 1b deploys L2 after the load test and nothing puts load on it before the revert. AC4 "the service scales out on it" cannot be shown. | E9-T10:27-29. Also: 1.5 QPS x at most about 8 s is about 12 open streams, below the target of 60, so a repeat at the L1 rate does not scale out | "check the task sizes of 07 and the `open_streams` target" -> "run `python tests/load/run.py` again with the stub still on, and raise the QPS until `open_streams` is above 60 per task and the service scales out (rate and time: ASSUMPTION, written in the report); check the task sizes of 07 and the `open_streams` target" |
| F3 | E7-T7:44, :62 | The ledger import role may write only `ledger/*`, but the export of E8-T6 writes `langfuse-units/<YYYY-MM>.json`. The export gets access denied, and E9-T3 AC13 cannot pass. (Older gap; the new AC13 depends on it.) | E7-T7:44 "ledger import: get and put on `ledger/*`"; E8-T6:22 | E7-T7:44 "get and put on `ledger/*` of the persist bucket" -> "get and put on `ledger/*` and `langfuse-units/*` of the persist bucket". E7-T7:62 "can get and put `ledger/*`" -> "can get and put `ledger/*` and `langfuse-units/*`" |

## New defects: nit

| id | file:line | defect | exact text change |
|---|---|---|---|
| n1 | arch/deep-dive/16-everything-as-code.md:73 | Old owner of a live proof | "test it in E7-T23." -> "E9-T5 records it live (AC4)." |
| n2 | arch/decision-logs.md:67 | Old owner of the `skip_destroy` proof | "(ASSUMPTION; E7-T23 proves it)" -> "(ASSUMPTION; E9-T5 proves it live)" |
| n3 | arch/deep-dive/14-delivery-workflows.md:111 | Says `env-up` only calls others; three jobs have own steps | "(umbrella, only calls the others in order)" -> "(umbrella, calls the others in order; only `register`, `report-env` and `write-manifest` have own steps)" |
| n4 | E7-T3:26 | `test_env_admin_jobs_use_demo` is in no criterion | Add the criterion: "- [ ] Given a workflow job that assumes `env-admin` without `environment: demo`, then `tests/infra/test_workflows.py::test_env_admin_jobs_use_demo` fails; on the files of the repo it passes." |
| n5 | E7-T14:34 | `write-manifest` can overwrite `smoke.status` in `env-report.json` | "`write-manifest` adds the duration of each job, `_smoke` included, and uploads it again." -> "`write-manifest` reads `envs/<env_id>/env-report.json` again, adds the duration of each job, `_smoke` included, keeps every other field and uploads it." |
| n6 | E8-T24:8 | Uses `ops-prod` of E8-T20 directly | Add `"E8-T20"` to `depends_on` |
| n7 | E8-T18:27 | Does not say how the prod job knows the demo bucket name | After "from the demo bootstrap bucket" add " (name from the GitHub variable `DEMO_BUCKET` of environment `prod`, ASSUMPTION)" |
| n8 | E9-T3:31 | AC14 fails if the question is already cached | "Ask one question as a user of the first firm" -> "Ask one question not asked before in this env as a user of the first firm" |
| n9 | E9-T3:29, :31 | `<id>` can be read as the env that is already destroyed | :29 "with a new env id" -> "with a new env id `<id2>`"; :31 "`env-down.yml -f env_id=<id>" -> "`env-down.yml -f env_id=<id2>" |
| n10 | E9-T1:8 | Its test commands use tickets that are not in `depends_on` | Add `"E2-T15", "E4-T9", "E8-T4", "E8-T24"` |
| n11 | E9-T5:30 | Step 4 and AC15 (:60) differ on the number of deploys | "4. On `<env>`: deploy twice with ... if it has only one deploy." -> "4. On `<env>`: run `gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=current -f scope=all` once (AC15), and once more if the env then has only one deploy." |
| n12 | E9-T5:34 | No rule for a `master` that did not move | After "on a newer master sha" add " (if `master` has not moved since `<env>` was deployed, merge a commit first)" |
| n13 | E9-T11:28 | Offers `deploy-frontend.yml` for prod, which has no `env` input (older) | Delete " (or `deploy-frontend.yml`, 17.11)" |

After F1, n6 and n10 the boss regenerates the `depends_on` columns of `plan.md`.

## Accepted findings: E7, arch 14, arch 16 (37 findings on 43 lines)

| finding | file:line | state |
|---|---|---|
| E7a E7-T5:47 | E7-T5:47 | closed |
| E7a E7-T4:26 (ruling E7-2) | E7-T4:26 | closed |
| E7a E7-T4:26, criteria | E7-T4:47 | closed |
| E7a E7-T4:26, 16.4 step 15 | arch 16:94 | closed |
| E7a E7-T3:26 and 7b ruling | E7-T3:26 | closed |
| E7a E7-T3:26, criterion | E7-T3:47 | closed |
| E7a E7-T12:43 | E7-T12:43 | closed |
| E7a E7-T12:43, depends_on | E7-T12:8 | closed |
| E7a E7-T5:31 | E7-T5:31 | closed |
| E7a E7-T3:8 | E7-T3:8 | closed |
| E7a E7-T5:8 | E7-T5:8 | closed |
| E7a E7-T6:8 | E7-T6:8 | closed |
| E7a E7-T8:8 | E7-T8:8 | closed |
| E7a E7-T9:8 | E7-T9:8 | closed |
| E7a E7-T11:8 | E7-T11:8 | closed |
| E7a E7-T5:23 | E7-T5:23 | closed |
| E7a E2-T2:45 | E2-T2:45 | closed |
| E7a E7-T9:72 | E7-T9:72 | closed |
| E7a E7-T12:67 | E7-T12:49 | closed |
| E7a E7-T12:31 (ruling E7-1) | E7-T12:31 | closed |
| E7b E7-T15:22/36/38 | E7-T15:22, :36, :38 | closed |
| E7b E7-T14:30 (ruling E7-3) | E7-T14:30 | closed |
| E7b E7-T14:34 | E7-T14:34 | closed |
| E7b E7-T14:48 | E7-T14:48 | closed |
| E7b E7-T13:30 | E7-T13:30, :57 | closed |
| E7b E7-T22:27 | E7-T22:27, :45 | closed |
| E7b E7-T23:35 | E7-T23:35 | closed |
| E7b E7-T23:8 | E7-T23:8 | closed |
| E7b E7-T25:8 | E7-T25:8 | closed |
| E7b E7-T19:59 | E7-T19:59 | closed |
| E7b E7-T17:31 | E7-T17:31 | closed |
| E7b epic.md:66 | E7 epic.md:66 | closed |
| E7b E7-T21:40 | E7-T21:41 | closed |
| E7b E7-T23:3 | E7-T23:3 | closed |
| E7b epic.md:44 | E7 epic.md:44 | closed |
| E2 E7-T4:23 | E7-T4:23 | closed |
| E3 maps (ruling E3-3) | E7-T13:30, :56 | closed |
| E8 row for E7-T13 | E7-T13:34 | closed |
| E8 row for E7-T12 | E7-T12:46 | closed |
| E9 arch 14.5 row 1f | arch 14:117 | closed |
| E9 pointers | E7-T5:39 | closed |
| ruling E7-4, `skip_destroy` | arch 16:67 | closed |
| ruling E7-4, `ci-infra` row | arch 14:36 | closed |

## Accepted findings: E8 (24)

| finding | file:line | state |
|---|---|---|
| E8 1 (epic part) | E8 epic.md:68 | closed |
| E8 2 prod SPA zip | E8-T18:27, :35, :49; E8-T9:27, :29, :42, :45 | closed (text; live apply: F1) |
| E8 3 saved query | E8-T3:8, :26, :46 | closed |
| E8 4 kind job, option A | E8-T25:23-24, :34, :40 | closed |
| E8 5 guard | E8-T10:22 | closed |
| E8 6 open_streams owner | E8-T15:36 | closed |
| E8 7 | E8-T22:8 | closed |
| E8 8 | E8-T2:8 | closed |
| E8 9 runbook images section | E8-T20:34, :54 | closed |
| E8 10 epic exit lines | E8 epic.md:60, :65 | closed |
| E8 11 frontend_sha | E8-T18:22, :40 | closed |
| E8 12 WAF rule count | E8-T14:41 | closed |
| E8 13 test users | E8-T24:24 | closed |
| E8 14 live run | E8-T24:26 | closed |
| E8 15 README test | E8-T25:41 | closed |
| E8 16 smoke login | E8-T21:29 | closed |
| E8 17 plan JSON | E8 epic.md:57 | closed |
| E8 18 | E8-T18:8 | closed |
| E4-E6 unit counter (ruling 3) | E8-T5:8, :25, :36, :41 | closed |
| E9 E8-T23 item 4 (ruling 7) | E8-T23:25, :32, :41 | closed |
| E9 load_step, E8-T24 side | E8-T24:25, :28, :51 | closed |
| moves D1 | E8 epic.md:65; E9-T3:55 | closed |
| moves D2, epic pointer | E8 epic.md:65; E9-T3:54 | closed |
| moves D3, epic pointer | E8 epic.md:68; E9-T7:71 | closed |

## Accepted findings: E9 and moves.md (34)

| finding | file:line | state |
|---|---|---|
| E9 blocker 1, drill inputs | E9-T5:24, :34, :35, :54, :55 | closed |
| E9 blocker 2 | E9-T6:32 | closed |
| E9 blocker 3 | E9-T7:53 | closed |
| E9 coverage data | E9-T1:28 | closed |
| E9 all tests | E9-T1:26-27 | closed |
| E9 classic protection | E9-T2:27, :45; E9-T3:30, :52 | closed |
| E9 index corpus (= D11) | E9-T2:49 | closed |
| E9 langfuse-sync by hand | E9-T7:35, :69; E8-T23:25, :41 | closed |
| E9 weekly-digest | E9-T7:31 | closed |
| E9 bad run id and AC6 | E9-T11:30, :47 | closed |
| E9 load_step order | E9-T10:28, :46 | closed (the ruled text makes F2) |
| E9 step 1 corpus | E9-T5:27 | closed |
| E9 AC15 | E9-T5:60 | closed |
| E9 depends_on | E9-T1:8, E9-T4:8, E9-T7:8 | closed |
| E9 rerank gate | E9-T4:50 | closed |
| E9 deletion protection, ESTIMATE | E9-T9:22, :31; E9-T10:22 | closed |
| E9 seed name | E9-T1:29; E4-T10:21 | closed |
| E9 E2E_QUESTION | E9-T1:29; E3-T13:29; E3-T12:32; E4-T10:21 | closed |
| E9 arch 14.5 row 1f | arch 14:117 | closed |
| E9 live-run pointers | E2-T13:62, E2-T14:38, E2-T16:39, E3-T11:41, E4-T7:34, E4-T10:27, E6-T5:27, E7-T5:39 | closed |
| moves D1 | E9-T3:31, :55 | closed |
| moves D2 | E9-T3:29, :31, :54 | closed (cannot pass live before F3) |
| moves D3 (AC23) | E9-T7:71 | closed |
| moves D4 | E9-T3:29, :50 | closed |
| moves D5 | E9-T3:43 | closed |
| moves D6 | E9-T1:45 | closed |
| moves D7 | E9-T3:43 | closed |
| moves D8 | E9-T4:56 | closed |
| moves D9 | E9-T4:52 | closed |
| moves D10 | moves.md row moves-e8-w3#13 | closed |
| moves D12 | E2 epic.md:92 | closed |
| E2 row, job name | E9-T1:28 | closed |
| E3 row, mock user | E9-T1:29 | closed |
| E3 ruling 1, mock login URL | E9-T1:29 | closed |

## Not checked
- `links.py` was not run. `check_plan.py` was run by the E9 checker and fails outside E9: E3-T1 `branch` and `pr` differ from commit 1d753c1 (now `null`, status `todo`; if this was not on purpose, restore them), and 4 "live words" lines in E2, E3, E5, E7 criteria.
- E8-T1, T4, T6, T7, T8, T11, T12, T13, T16, T17, T19 were not read again (no accepted finding, no change).
- E2 to E6 files, except where a row points to them. The tables of `plan.md`, `README.md`, `ticket-renumber.md`.
- No GitHub, AWS or web check. GitHub issue #492 needs the new title of E7-T23 at publish.
