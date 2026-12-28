# Fix log, Writer E8

| report:row or line | severity | file | applied / not applied | what changed, or the reason |
|---|---|---|---|---|
| part-E8: E9-T7 AC23; E8 epic.md:67 | blocker | E9-T7 | not applied | E9 file, Writer E9. epic.md:67 needs no change |
| part-E8: T18:27, T9 (prod SPA zip) | blocker | E8-T18, E8-T9 | applied | T18 item 6 copy by sha, criterion, test_prod_zip_copy; T9 items 4, 5 and two criteria |
| part-E8: T3 saved log query | fix | E8-T3 | applied | depends_on E3-T11, log widget, criterion (ruling E3.4) |
| part-E8: T25 kind job | fix | E8-T25 | applied | option A (ruling E8.1) |
| part-E8: T10 guard | fix | E8-T10 | applied | item 1 replaced. The E7-T13:34 part is for Writer E7 |
| part-E8: T15:36 | fix | E8-T15 | applied | load test E9-T10 sets the value |
| part-E8: T22 depends_on | fix | E8-T22 | applied | added E8-T20 |
| part-E8: T2 depends_on | fix | E8-T2 | applied | added E2-T15 |
| part-E8: T20 item 8 | fix | E8-T20 | applied | images bullet and criterion text |
| part-E8: epic.md:64-65, E9-T3 AC2 | fix | E8 epic.md | applied | E8 part. Merged with part-moves D1. E9-T3 part is for Writer E9 |
| part-E8: T18 frontend_sha | fix | E8-T18 | applied | input and criterion |
| part-E8: T14:41 | fix | E8-T14 | applied | 4 rules. The E7-T12:46 part is for Writer E7 |
| part-E8: T24:24 | nit | E8-T24 | applied | who creates test tenants and users |
| part-E8: T24:26 | nit | E8-T24 | applied | "Live run: E9-T10." |
| part-E8: T25:42 | nit | E8-T25 | applied | command in the PR, test_base_shape |
| part-E8: T21:29 | nit | E8-T21 | applied | login method |
| part-E8: epic.md:57 | nit | E8 epic.md | applied | "The tests show:" |
| part-E8: T18:8 | nit | E8-T18 | applied | added E7-T21 |
| part-E3: E3-T11:40 (owner E8-T3) | fix | E8-T3 | not applied | ruling E3.4: the part-E8 text wins. E3-T11 is not mine |
| part-E4-E6: E5-T12 / E8-T5 | fix | E8-T5 | applied | ruling E4-E6.3: depends_on E5-T12, one paragraph under item 3 that supplies unit_budget_ok() |
| part-moves: D1 | blocker | E8 epic.md | applied | sentence moved to the CI list, proof E2-T13 test_chat_over_budget (merged with the part-E8 epic row) |
| part-moves: D2, D3, D5, D7 | blocker/fix/nit | E9 files | not applied | they change only E9 files (Writer E9); no E8 file text changes |
| part-E9: T7:35 (langfuse-sync by hand), ruling E9.4 | fix | E8-T23 | applied | workflow_dispatch (sync, prod approval), test_workflow_triggers, criterion. E9-T7 text is for Writer E9 |
| part-E2: fa-valkey alarm row | fix | E2-T14 | not applied | E2 file; it only cites E8-T16 |

Counts: 24 rows; 20 applied (for the E8 part), 4 not applied (other owner or superseded).
Check: diff of before-fix/epic/E8-observability against the folder; 15 files changed, every hunk belongs to a row above.

## Round 2 (rulings.md "Update 19:25")

| report:row or line | severity | file | applied / not applied | what changed, or the reason |
|---|---|---|---|---|
| round 2: part-E9 ruling T7 `langfuse-sync.yml` | fix | E8-T23 | applied | exact sentence after "`--check` once a week."; round 1 sentence removed |
| round 2: consequence | fix | E8-T23 | applied | trigger criterion: "(sync)" -> "(sync, then `--check`)"; criterion and test kept |
| round 2: part-moves ruling D1 (replaces round 1 D1 row) | blocker | E8 epic.md | applied | CI move undone; live line names E9-T3 AC14 (budget) and AC13 (unit counter). `fa-llm-spend` threshold 20 stays in the CI list (part-E8 row) |
| round 2: consequence of ruling T10 | fix | E8-T24 | applied | item 7: own PR 1b, reverted by PR 2 |
| round 2: consequence check, E8-T24 item 4 | - | E8-T24 | not applied (report only) | item 4 says "A second PR reverts them", "them" = the load_test variables, so PR 1b's `load_step` is not named there; the launch-gate criterion says "the two PRs" though there are now PR 1, 1b and 2 |

Round 2 counts: 5 rows; 4 applied, 1 report only. The round 1 D1 row (moved to CI) no longer holds.
