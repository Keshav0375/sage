FAIL

# Independent check: moved live checks (step replan-check, part-moves)

`N/moves.md` has 101 rows (101 unique row ids): count confirmed. Result: 96 proved, 5 partly, 0 not proved. But 3 live checks that are NOT rows of moves.md are proved nowhere (D1-D3).
Severity: 3 blocker, 3 fix, 6 nit. Paths below are under `context/finadvisor/epic/`.

## Defects

| severity | ticket file:line | defect | evidence | exact text change |
|---|---|---|---|---|
| blocker (D1) | E8-observability/epic.md:64; E9 E9-T3 | "A tenant at its budget gets passages only, other tenants are not affected" is assigned to E9-T3, but no E9 step or criterion does it. No moves row | old E8 epic.md:58 at 1d753c1; E9-T3 AC1-AC12 have no tenant-budget check. CI test exists (E2-T13 `test_budget.py`) | NEEDS DECISION (no command lowers a tenant budget on the demo). Either add an E9-T3 criterion once the command is chosen, or epic.md:64 `A tenant at its budget gets passages only, other tenants are not affected; ... : E9-T3.` -> move that sentence to the CI list as `proved by backend/tests/integration/test_budget.py (E2-T13)` |
| blocker (D2) | E8-observability/epic.md:64; E9-end-to-end-demo/tickets/E9-T3-live-observability-check.md:52 | "the unit counter persists across an env-down/up cycle: E9-T3" but E9-T3 never reads the counter. No moves row | old E8 epic.md:62; E9-T3:29 and :49 compare ledger money only; E8-T6:22 stores the counter in `langfuse-units/<YYYY-MM>.json` | after line 52 add: `- [ ] AC13: the count in s3://$PERSIST_BUCKET/langfuse-units/<YYYY-MM>.json after the env-down of step 8 is at or above the count read after the env-down of step 6. Proof: both objects.` and in step 6 add after the env-down: `Read that object.` |
| blocker (D3) | E8-observability/epic.md:67; E9-end-to-end-demo/tickets/E9-T7-first-prod-deploy.md:70 | "The metric names and alarms on prod ... : E9-T7" (old: 15 custom metric names and 14 alarms exist) but E9-T7 has no such criterion (only AC18 `open_streams`, AC19 one alarm, AC20). No moves row | old E8 epic.md:59; E9-T7:66-70 | after line 70 add: `- [ ] AC23: After step 7: aws cloudwatch describe-alarms --alarm-name-prefix fa- lists the 14 alarms of E8-T16, and aws cloudwatch list-metrics --namespace FinAdvisor lists no name outside the 15 of E8-T3 (a name not yet emitted is noted) (outputs in the PR).` |
| fix (D4) | E9-end-to-end-demo/tickets/E9-T3-live-observability-check.md:29,49 (row 69) | AC9 cannot pass: `ledger_export mtd` reads only the S3 object. Before env-down it shows the previous export (or 0), not this env's rows | E2-T13:52 "`mtd ...`: no database; prints the sum of `cost_usd` in the object"; E8-T6:24 export runs only at env-down | step 6 `note month-to-date (... mtd ..., with at least 3 ledger rows), gh workflow run env-down.yml` -> `run export as an ecs run-task of the ledger-import task definition (command ["src.llm_gateway.ledger_export","export"], E8-T6 item 3), then note month-to-date (mtd, at least 3 ledger rows), gh workflow run env-down.yml` |
| fix (D5) | E9-end-to-end-demo/tickets/E9-T3-live-observability-check.md:42 | "Logs contain no prompt, question or answer text (grep on the smoke run)" is weaker in E9: one turn, `api` lines only, no answer or prompt text | old E8 epic.md:61; new epic.md:65 assigns it to E9-T3 | `the api log lines of that turn carry the same trace_id and no secret or question text` -> `the api log lines of that turn carry the same trace_id, and a search of the api and kong log groups for the question, answer and prompt text of the 20 smoke turns of step 2 finds 0 lines and no secret` |
| fix (D6) | E9-end-to-end-demo/tickets/E9-T1-full-stack-local-run.md:45 (row 16) | The check `grep -il ... <folder>` has no `-r`: on a folder it prints nothing on stdout even when a file holds the word | run here: a file with `authorization` in folder x gave `x is a directory`, exit 1, no match | `grep -il 'authorization\|api-key' backend/tests/fixtures/cassettes` -> `grep -rilE 'authorization|api-key' backend/tests/fixtures/cassettes` |
| nit (D7) | E9-T3:42; E8 epic.md:62 | "one generation per /llm/* call, none from the api SDK" is weaker in AC2 ("has the plugin generation") | old E8 epic.md:56 | `its Langfuse trace has the plugin generation` -> `its Langfuse trace has one plugin generation per /llm/* call of the turn and none from the api SDK` |
| nit (D8) | E9-T4:56 (row 2) | the failing-contract quarantine row cannot fail on a clean live run | E4-T9:42 proves it with an injected duplicate | `a failing contract writes a quarantine_items row with stage contract` -> `the quarantine count with stage contract is recorded (the failing case is test_dbt_contract.py::test_failure_writes_quarantine)` |
| nit (D9) | E9-T4:52 (row 9) | abort and failed-upload cases are not exercised by step 5 | E5-T3 contract tests (named in the row) cover them | after `a set PERSIST_BUCKET with a failed upload fails the job` add `(workflow contract tests; not forced live)` |
| nit (D10) | N/moves.md row moves-e8-w3#13 | pointer names only AC1 | E9-T10 AC2 (CPU, lock time, memory, search) and AC3 (fuse 429) | `E9-T10 \| AC1` -> `E9-T10 \| AC1; AC2; AC3` |
| nit (D11) | E9-T2:49 (row 4) | `index.yml -f env_id=<id>` names no corpus; the second run must repeat the same sources | E7-T13:33 inputs `env_id` and `corpus` | `gh workflow run index.yml -f env_id=<id>` -> `gh workflow run index.yml -f env_id=<id> -f corpus=skeleton` |
| nit (D12) | E2-llm-gateway/epic.md:92 | says E9-T2 is the live run for timings; E9-T2 has no timing criterion for first token or full answer | E9-T4 AC11 (`slo_check.py`) holds them | `(live run: E9-T2 for timings, E9-T4 for evaluation)` -> `(live run: E9-T4)` |

## All 101 rows

"source test" = each test named in the row is in the current source ticket, or in the sibling ticket given in the note (checked by script on names, not by running tests).

| # row | owner key now | E9 criterion | proves | source test | note |
|---|---|---|---|---|---|
| 1 moves-E4#1 | E4-T9 | E9-T4 AC9 | yes | yes |  |
| 2 moves-E4#2 | E4-T9 | E9-T4 AC10 | partly | yes | Quarantine-on-bad-contract half is not exercised live (clean run); proved by E4-T9 test_failure_writes_quarantine (nit D8) |
| 3 moves-E4#3 | E4-T10 | E9-T1 AC5 | yes | yes |  |
| 4 moves-E4#4 | E4-T2 | E9-T2 AC6 | yes | yes | index.yml dispatch names no corpus (nit D11) |
| 5 moves-E4#5 | E4-T4, T5, T6 | E9-T4 AC1 | yes | yes | source tests in E4-T4/T5/T6 |
| 6 moves-E4#6 | E4-T11 | E9-T7 AC17 | yes | yes |  |
| 7 moves-E5#1 | E5-T2 | E9-T4 AC2 | yes | yes |  |
| 8 moves-E5#2 | E5-T2 | E9-T4 AC3 | yes | yes |  |
| 9 moves-E5#3 | E5-T3 | E9-T4 AC6 | partly | yes | Abort/failure upload cases are written but the step runs only a good run; contract tests cover them (nit D9) |
| 10 moves-E5#4 | E5-T5 | E9-T4 AC7 | yes | yes |  |
| 11 moves-E5#5 | E5-T7 | E9-T4 AC7 | yes | yes |  |
| 12 moves-E5#6 | E5-T10 | E9-T4 AC5 | yes | yes | S3 report test is in E5-T2 |
| 13 moves-E5#7 | E5-T12 | E9-T4 AC8 | yes | yes |  |
| 14 moves-E5#8 | E5 epic | E9-T4 AC3 | yes | yes | source tests in E5-T2 and E7-T19 |
| 15 moves-E6#1 | E6-T2 | E9-T1 AC7 | yes | yes |  |
| 16 moves-e2#1 | E2-T7 | E9-T1 AC6 | partly | yes | The grep proof in AC6 cannot fail (D6) |
| 17 moves-e3#1 | E3-T13 | E9-T2 AC9 | yes | yes |  |
| 18 moves-e7a#1 | E7-T3 | E9-T2 AC1 | yes | yes |  |
| 19 moves-e7a#2 | E7-T3 | E9-T2 AC15 | yes | yes |  |
| 20 moves-e7a#3 | E7-T3 | E9-T3 AC1 | yes | yes |  |
| 21 moves-e7a#4 | E7-T3 | E9-T3 AC10 | yes | yes |  |
| 22 moves-e7a#5 | E7-T6 | E9-T2 AC4 | yes | yes |  |
| 23 moves-e7a#6 | E7-T6 | E9-T2 AC11 | yes | yes |  |
| 24 moves-e7a#7 | E7-T7 | E9-T2 AC11 | yes | yes |  |
| 25 moves-e7a#8 | E7-T9 | E9-T2 AC5 | yes | yes |  |
| 26 moves-e7a#9 | E7-T11 | E9-T2 AC3 | yes | yes (none needed) | build step, no code; no test needed (as the row says) |
| 27 moves-e7a#10 | E7-T11 | E9-T2 AC7 | yes | yes | two named tests are in E7-T7 and E7-T10 |
| 28 moves-e7a#11 | E7-T11 | E9-T5 AC5 | yes | yes |  |
| 29 moves-e7a#12 | E7-T11 | E9-T2 AC4 | yes | yes | test is in E7-T9 |
| 30 moves-e7a#13 | E7-T15 | E9-T2 AC3 | yes | yes |  |
| 31 moves-e7a#14 | E7-T15 | E9-T5 AC1 | yes | yes |  |
| 32 moves-e7a#15 | E7-T16 | E9-T2 AC4 | yes | yes |  |
| 33 moves-e7a#16 | E7-T17 | E9-T2 AC10 | yes | yes |  |
| 34 moves-e7a#17 | E7-T17 | E9-T2 AC10 | yes | yes |  |
| 35 moves-e7a#18 | E7-T17 | E9-T5 AC2 | yes | yes |  |
| 36 moves-e7a#19 | E7-T20 | E9-T2 AC1 | yes | yes |  |
| 37 moves-e7a#20 | E7-T20 | E9-T5 AC3 | yes | yes |  |
| 38 moves-e7a#21 | E7-T25 | E9-T5 AC12 | yes | yes |  |
| 39 moves-e7a#22 | E7-T25 | E9-T5 AC13 | yes | yes | test is in E7-T24 |
| 40 moves-e7b#1 | E7-T4 | E9-T3 AC11 | yes | yes |  |
| 41 moves-e7b#2 | E7-T4 | E9-T2 AC2 | yes | yes |  |
| 42 moves-e7b#3 | E7-T4 | E9-T2 AC2 | yes | yes |  |
| 43 moves-e7b#4 | E7-T25 | E9-T1 (changed, not moved) AC1 | yes | yes | replaced by decision, not live |
| 44 moves-e7b#5 | E7 epic.md | E9-T2 AC3 | yes | yes | epic row; source tests in E7 tickets |
| 45 moves-e7b#6 | E7 epic.md | E9-T2 AC10; AC14 | yes | yes | epic row; source tests in E7 tickets |
| 46 moves-e7b#7 | E7 epic.md | E9-T5 AC2 | yes | yes | epic row; source tests in E7 tickets |
| 47 moves-e7b#8 | E7 epic.md | E9-T5 AC3 | yes | yes | epic row; source tests in E7 tickets |
| 48 moves-e7b#9 | E7 epic.md | E9-T5 AC4 | yes | yes | epic row; source tests in E7 tickets |
| 49 moves-e7b#10 | E7-T5 | E9-T1 (changed, not moved) AC1 | yes | yes | replaced by a static test, not AWS; AC1 runs it |
| 50 moves-e7b#11 | E7-T5 | E9-T1 (changed, not moved) AC1 | yes | yes | replaced by a static test; AC1 runs it |
| 51 moves-e7b#12 | E7-T5 | E9-T1 (changed, not moved) AC1 | yes | yes | replaced by a static test; AC1 runs it |
| 52 moves-e7b#13 | E7-T12 | E9-T2 AC8 | yes | yes |  |
| 53 moves-e7b#14 | E7-T13/E7-T14 | E9-T2 AC13 | yes | yes |  |
| 54 moves-e7b#15 | E7-T13/E7-T14 | E9-T2 AC3 | yes | yes |  |
| 55 moves-e7b#16 | E7-T13/E7-T14 | E9-T5 AC1 | yes | yes |  |
| 56 moves-e7b#17 | E7-T21/E7-T22 | E9-T5 AC10 | yes | yes |  |
| 57 moves-e7b#18 | E7-T21/E7-T22 | E9-T5 AC11 | yes | yes | replaced design; proof is the unit test plus a live frontend rollback |
| 58 moves-e7b#19 | E7-T21/E7-T22 | E9-T5 AC15 | yes | yes |  |
| 59 moves-e7b#20 | E7-T21/E7-T22 | E9-T5 AC7 | yes | yes |  |
| 60 moves-e7b#21 | E7-T23 | E9-T5 AC14 | yes | yes |  |
| 61 moves-e7b#22 | E7-T23 | E9-T5 AC4 | yes | yes |  |
| 62 moves-e7b#23 | E7-T23 | E9-T5 AC6 | yes | yes |  |
| 63 moves-e7b#24 | E7-T23 | E9-T5 AC7 | yes | yes |  |
| 64 moves-e7b#25 | E7-T23 | E9-T5 AC8 | yes | yes |  |
| 65 moves-e8-w1#1 | E8-T3 | E9-T3 AC3 | yes | yes |  |
| 66 moves-e8-w1#2 | E8-T4 | E9-T3 AC4 | yes | yes |  |
| 67 moves-e8-w1#3 | E8-T4 | E9-T2 AC12 | yes | yes |  |
| 68 moves-e8-w1#4 | E8-T5 | E9-T3 AC7 | yes | yes |  |
| 69 moves-e8-w1#5 | E8-T6 | E9-T3 AC9 | partly | yes | AC9 cannot pass as written: mtd reads the S3 object, not the DB (D4) |
| 70 moves-e8-w2#1 | E8-T9 | E9-T7 AC3 | yes | yes |  |
| 71 moves-e8-w2#2 | E8-T9 | E9-T7 AC1 | yes | yes |  |
| 72 moves-e8-w2#3 | E8-T9 | E9-T7 AC2 | yes | yes |  |
| 73 moves-e8-w2#4 | E8-T10 | E9-T7 AC4 | yes | yes |  |
| 74 moves-e8-w2#5 | E8-T10 | E9-T7 AC16 | yes | yes |  |
| 75 moves-e8-w2#6 | E8-T10 | E9-T7 AC5 | yes | yes |  |
| 76 moves-e8-w2#7 | E8-T11 | E9-T7 (domain: E9-T8 by the table) E9-T7 AC7; E9-T8 AC1 | yes | yes |  |
| 77 moves-e8-w2#8 | E8-T13 | E9-T7 AC9 | yes | yes |  |
| 78 moves-e8-w2#9 | E8-T13 | E9-T7 AC20 | yes | yes |  |
| 79 moves-e8-w2#10 | E8-T14 | E9-T7 AC6 | yes | yes |  |
| 80 moves-e8-w2#11 | E8-T14 | E9-T7 AC7 | yes | yes | test in E8-T11 |
| 81 moves-e8-w2#12 | E8-T14 | E9-T7 AC8 | yes | yes |  |
| 82 moves-e8-w2#13 | E8-T14 | E9-T7 AC9 | yes | yes | tests in E8-T13 |
| 83 moves-e8-w2#14 | E8-T14 | E9-T7 AC10 | yes | yes | tests in E8-T12 |
| 84 moves-e8-w2#15 | E8-T17 | E9-T7 AC12 | yes | yes |  |
| 85 moves-e8-w3#1 | E8-T18 | E9-T7 AC11 | yes | yes |  |
| 86 moves-e8-w3#2 | E8-T18 | E9-T7 AC2 | yes | yes |  |
| 87 moves-e8-w3#3 | E8-T19 | E9-T7 AC13 | yes | yes |  |
| 88 moves-e8-w3#4 | E8-T21 | E9-T8 AC4 | yes | yes |  |
| 89 moves-e8-w3#5 | E8-T21 | E9-T8 AC5 | yes | yes |  |
| 90 moves-e8-w3#6 | E8-T21 | E9-T8 AC6; AC7 | yes | yes |  |
| 91 moves-e8-w3#7 | E8-T21 | E9-T8 AC8 | yes | yes |  |
| 92 moves-e8-w3#8 | E8-T21 | E9-T8 AC3 | yes | yes |  |
| 93 moves-e8-w3#9 | E8-T22 | E9-T7 AC2 | yes | yes |  |
| 94 moves-e8-w3#10 | E8-T22 | E9-T9 AC1 | yes | yes |  |
| 95 moves-e8-w3#11 | E8-T22 | E9-T9 AC2; AC4; AC5; AC6 | yes | yes |  |
| 96 moves-e8-w3#12 | E8-T23 | E9-T3 AC8 | yes | yes |  |
| 97 moves-e8-w3#13 | E8-T24 | E9-T10 AC1 | partly | yes | AC1 alone omits fuse 429 and CPU values; AC2 and AC3 prove them (nit D10) |
| 98 moves-e8-w3#14 | E8-T24 | E9-T10 AC4 | yes | yes |  |
| 99 moves-e8-w3#15 | E8-T24 | E9-T10 AC5 | yes | yes |  |
| 100 moves-e8-w3#16 | E8-T24 | E9-T10 AC6 | yes | yes |  |
| 101 moves-e8-w3#17 | E8-T24 | E9-T10 AC7 | yes | yes |  |

## Lost-check search (task step 4)

- Script over `N/review/E2.diff`-`E8.diff`: every removed line matching live words (built env, real, live, on AWS, run link, in the PR, `aws `, gh workflow, from a laptop, manual, deployed) whose text is in no current E2-E8 file; also every removed `- [ ]` line. Each hit maps to a row, to a kept or renamed criterion, or to a GitHub/CI check that is not an AWS live check. No lost ticket criterion found.
- The diffs hold tickets only, so I also ran `git diff 1d753c1` on the E2-E8 `epic.md` files and compared the old and new "Exit criteria". E3, E4, E6, E7 and E5 live items are covered. E8 is not: D1-D3, D5, D7.

## Read and not checked

- Read in full: README, moves.md (all 101 rows), all 11 E9 tickets. Source tickets: by targeted search, not in full.
- Diffs: E2-E8 were filtered by script; only parts were read by eye.
- Not checked: whether the E9 steps can be built (except where it decides a row), whether source tests are good beyond their names, the other README checks (order, depends_on), AWS behaviour (no web).

## Rulings

Paths relative to `context/finadvisor/epic/`. The three old lines were confirmed with `git show 1d753c1:context/finadvisor/epic/E8-observability/epic.md` (lines 58, 59, 62).

- **D1 tenant budget: UPHELD (blocker), text CHANGED. The check stays live** (moving it to the CI list would lose a live check, against done-when). `tenant-create` cannot lower a budget (E8-T20 item 2: "A second run changes no row"), but `ledger_export import` sets `used_usd` from a file (E2-T13:51) and the demo has the `ledger-import` task (E7-T9:34). E9-T3, new step after step 7, before the last `env-down`:
  "7b. Budget: first run the `ledger-import` task with `["src.llm_gateway.ledger_export","export"]` and read `langfuse-units/<YYYY-MM>.json` (AC13). Upload `s3://$PERSIST_BUCKET/ledger/drill/budget.jsonl` with one line in the row format of E2-T13: a new uuid `id`, `tenant_id` of the first firm, `turn_id` null, `month` the first day of this month, `estimated` false, `provider` and `model` `drill`, tokens 0, `cost_usd` "4.00". Run the task with `["src.llm_gateway.ledger_export","import","--key","ledger/drill/budget.jsonl"]`. Ask one question as a user of the first firm, then as a user of the second firm. Then end with `env-down.yml -f env_id=<id> -f skip_ledger_export=true`, so the drill row never reaches the monthly ledger (ASSUMPTION), and delete the drill object."
  Criterion: "- [ ] AC14: the first firm gets `degraded` `retrieval_only` with passages; the second firm gets a live answer. Proof: both SSE outputs."
- **D2 unit counter: UPHELD (blocker), report text accepted with the read point moved:** the second count is the one read in step 7b (after the manual export), because `env-down` then skips the export. AC13: "the count in `langfuse-units/<YYYY-MM>.json` read in step 7b is at or above the count read after the `env-down` of step 6. Proof: both objects." Evidence: E8-T6 item 1 (export writes, import reads that object); E9-T3 step 6 compares money only.
- **D3 prod metrics and alarms: UPHELD (blocker), report AC23 accepted.** Evidence: E8 `epic.md:67`; E9-T7 has AC18-AC20 only (single alarm); E8-T16:27-37 alarms are all named `fa-*`; E8-T3 item 1 names 15 metrics in namespace `FinAdvisor`.
- **D4 `mtd` in E9-T3 AC9: UPHELD (fix), text CHANGED.** `mtd` reads only the S3 object (E2-T13:52), so the report's fix repairs "before env-down" but the value after `env-up` would read the same object and pass even if the import failed. Text: step 6 "run the `ledger-import` task (E7-T9) with `["src.llm_gateway.ledger_export","export"]`, note `mtd` (at least 3 ledger rows), `env-down`, `env-up` with a new env id, run the task with `["src.llm_gateway.ledger_export","export","--key","ledger/drill/after-import.jsonl"]`, then `mtd --key ledger/drill/after-import.jsonl`". AC9 compares these two numbers (the second comes from the new database only).

D5 and D6 were read and agree with the files (D5: the text should name what is searched, since answers are not stored: each question of `scripts/smoke/questions.json`, one phrase of the static policy and one phrase of the AC2 answer). D7-D12 were not ruled.

Count after rulings: 3 blocker, 3 fix, 5 nit (D11 is counted in part-E9).

Checkers: E4-E6 a7c0582a67544bfd3; E9 a5363a2f187bb0c86; moves ac0cd30f28cdd8e25; ruling <ruling>.
