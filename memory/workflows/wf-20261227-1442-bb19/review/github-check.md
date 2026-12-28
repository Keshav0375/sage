PASS after boss rulings (boss:reviewer, 2026-12-28): epic Size waived, #377 accepted as history. #498 and #505 were published again after this check; the boss read both bodies and found the new text, no independent checker did. The checker's original report (a5c58e8633929605f) follows unchanged.
FAIL

Independent read-only check of Keshav0375/FinAdvisor and user board 7 (2026-12-28). Fetched: 472 issues, 161 board items. Files: 160 (30 done, 130 not done: 122 tickets, 8 epics). The FAIL comes from the literal rule "Size filled" on the 8 epic rows. Titles, criteria, parents, ticket order and board ticket fields match.

| check | compared | different |
|---|---|---|
| 1 issue exists / open / title | 130 / 130 / 130 | 0 |
| 2 acceptance criteria in body (1178 items) | 130 files | 0 |
| 3 parent | 122 | 0 |
| 3 sub-issue order E2..E9 | 8 | 1 |
| 4 on board | 130 | 0 |
| 4 fields filled | 772 | 8 |
| 4 Task ID equals file / Size equals file | 130 / 122 | 0 |
| 5 open labelled issue without file / duplicate key | 131 / 131 | 0 |
| 6 #364 closed | 1 | 0 |
| 7 E2-T3 (#514) body names 525 | 1 | 0 |
| 8 Status of #473, #355, #409 | 3 | 0 |

## Differences

### Fix: epic rows have an empty board Size
The line numbers point at the `issue:` line. No epic.md has a `size` key, so there is no file value to equal. The done epics #1 and #356 are also empty on the board, so this may be the convention.

| issue | file | present | change needed |
|---|---|---|---|
| #355 | epic/E2-llm-gateway/epic.md:10 | Size empty | set board 7 Size, or waive Size for epics |
| #361 | epic/E3-spa/epic.md:10 | Size empty | same |
| #357 | epic/E4-data-platform/epic.md:10 | Size empty | same |
| #358 | epic/E5-evaluation-llmops/epic.md:10 | Size empty | same |
| #359 | epic/E6-safety/epic.md:10 | Size empty | same |
| #354 | epic/E7-infra-and-delivery/epic.md:10 | Size empty | same |
| #360 | epic/E8-observability/epic.md:10 | Size empty | same |
| #525 | epic/E9-end-to-end-demo/epic.md:10 | Size empty | same |

ASSUMPTION: the rule "Size filled" covers epics, so this counts as a failure.

### Nit: #355 (E2) has one extra, closed sub-issue
- Present: 18 sub-issues. The first 17 are in ticket number order; the last is #377 "[Removed] ... Ollama /llm/local" (CLOSED, board Status Closed, Task ID E15-T7).
- It has no ticket file; state.md:26 and epic/plan.md:343 record it as removed on purpose.
- Change needed: remove #377 as a sub-issue of #355, or accept it as history.

## Method notes
- Titles of tickets use `[Fin-E2T04] <title>`; this was accepted as holding the key E2-T4.
- Criteria: links reduced to their text, `#N` references removed and whitespace collapsed on both sides; each file item had to be a substring of the body. No mismatch, so none needed a look by eye.

## Not checked
- Extra or stale criteria in an issue body that are not in the file (the check is one-way).
- Body text outside the acceptance criteria (except the 525 mention in #514).
- Values of Epic, Lane, Phase and Status (only filled, except the three Status values in check 8).
- Done files (30) and their issues.
