# Writer E9: fix log

Baselines: review/before-fix/epic/E9-end-to-end-demo/, review/before-fix/moves.md. T<n> = E9-T<n> ticket.

| report:row or line | severity | file | applied / not applied | what changed, or the reason |
|---|---|---|---|---|
| part-E9: T5 drill inputs (:24, :34, :35, AC9, AC10) | blocker | T5 | applied | Line 24, step 8, step 9, AC9, AC10. The last sentence of step 9 (version id deploy) stays. Inner backticks removed inside the `manifest=new:<...>` command so the code span renders. The row's note on arch 14 row 1f belongs to Writer E7 |
| rulings E9 item 1 | ruling | T5 | applied | Sentence added at the end of step 8, verbatim |
| part-E9: T6:32 | blocker | T6 | applied | Step 7 uses deploy-demo.yml |
| part-E9: T7:53 AC5 (+ rulings E9 item 3) | blocker | T7 | applied | AC5 replaced (laptop check plus test) |
| part-E9: T1:28, :41 coverage | fix | T1 | applied | Step 3 |
| part-E2:23 `coverage` job name | nit | T1 | applied (merged) | The text of the row above names `backend-coverage`; the old phrase is gone |
| part-E9: T1:26, :40 all tests | fix | T1 | applied | Steps 1 and 2 |
| part-E9: T2:27, :45; T3 step 7, AC11 | fix | T2, T3 | applied | Classic protection fallback |
| part-E9: T2:49 `corpus` | fix | T2 | applied | `-f corpus=skeleton` |
| part-moves: D11 | nit | T2 | applied (same change as above) | once |
| part-E9: T7:35 langfuse sync by laptop | fix | T7 | not applied | rulings E9 item 4: keep `langfuse-sync.yml` by hand; E8-T23 adds `workflow_dispatch`. T7 step 9 and AC21 unchanged |
| part-E9: T7:35 weekly-digest | fix | T7 | applied | Step 5 |
| part-E9: T11:30 backend bad run (+ ruling 5) | fix | T11 | applied | Step 6: run id of a drill-branch env-up as in E9-T5 step 1 (no inner backticks) |
| part-E9: T11 AC6 (+ rulings E9 item 5) | fix | T11 | applied | AC6 replaced; step 6 frontend part is now a change to another sha and back by hand |
| part-E9: T10:28 (+ rulings E9 item 6) | fix | T10 | applied | Step 4: separate PR 1b; "in `terraform/app/` only" dropped, because the ruling allows `infra-prod` for core sizes |
| part-E9: T5:27 corpus | nit | T5 | applied | step 1 |
| part-E9: T5:60 AC15 | nit | T5 | applied | AC15 |
| part-E9: depends_on T1, T4, T7 (+ rulings E9 item 8) | nit | T1, T4, T7 | applied | Keys added. The plan.md part is not applied (boss regenerates) |
| part-E9: T4:50 rerank gate row | nit | T4 | applied | AC4 |
| part-E9: T9:31, :22; T10:22 | nit | T9, T10 | applied | deletion protection; (ESTIMATE) twice |
| part-moves: D1 | blocker | E8 epic.md | not applied here | rulings E9 item 7: CI list of the E8 epic (Writer E8). No E9 change |
| part-moves: D2 (+ rulings E9 item 7) | blocker | T3 | applied | AC13 added; "Read that object." after env-down in step 6 |
| part-moves: D3 / part-E8: AC23 (+ rulings E9 item 7) | blocker | T7 | applied | AC23 with the part-E8 text. E8 epic.md:67 is Writer E8 |
| part-moves: D4 | fix | T3 | applied | Step 6: export run-task first |
| part-moves: D5 | fix | T3 | applied | AC2 |
| part-E8: E9-T3 AC2 "no secret, prompt, question or answer text" | fix | T3 | not applied | rulings E9 item 7: D5 wins. The E8 epic.md part of the row is Writer E8 |
| part-moves: D6 | fix | T1 | applied | AC6 grep -rilE |
| part-moves: D7 | nit | T3 | applied (merged with D5 in AC2) | one plugin generation per call. E8 epic.md is not mine |
| part-moves: D8 | nit | T4 | applied | AC10 |
| part-moves: D9 | nit | T4 | applied | AC6 |
| part-moves: D10 | nit | moves.md | applied | row moves-e8-w3#13: AC1; AC2; AC3 |
| part-moves: D12 | nit | E2 epic.md | not applied | E2 writer |
| part-E3:16 E9-T1:29 (+ rulings E3 item 2) | fix | T1 | applied | MOCK_LOGIN_TENANT_ID, MOCK_LOGIN_SUB |
| rulings E3 item 1 / brief: mock login URL | ruling | T1 | applied | Step 4: "The mock login is at `http://localhost:9100`." |
| rulings E8 item 2 | ruling | T3, T7 | applied | covered by the E9-T3 and E9-T7 rows above |

Counts: 35 rows. 31 applied (2 of them merged, 1 same change as another). 4 not applied (T7:35 sync: ruling; E8 AC2 wording: ruling; D1: E8 file; D12: E2 file).

## Round 2 (rulings "Update 19:25"; these rows replace the round 1 rows on the same subject)

| report:row or line | severity | file | applied / not applied | what changed, or the reason |
|---|---|---|---|---|
| round 2: part-E9 seed name, New defects E2E_QUESTION | nit | T1 | applied | Step 4: `python -m src.seed`, E2E_QUESTION. Mock-user text stays |
| round 2: part-moves D1 | blocker | T3 | applied | Step 7b, AC14. Step 8 is now only the sweep, so the last env-down occurs once (consequence) |
| round 2: part-moves D2 | blocker | T3 | applied | AC13 new text; step 6 keeps the read after env-down and names the object |
| round 2: part-moves D4 | fix | T3 | applied | Step 6 and AC9 |
| round 2: part-moves D5 note | fix | T3 | applied | AC2 names what is searched |
| round 2: part-E9 blocker 1 (a), (b) | blocker | T5 | applied | Step 8 uses the env-up run with <d4>; round 1 "Merge a small commit" removed; line 24 already applied; <d4> added to the throwaway envs (consequence) |
| round 2: part-E9 blocker 2 | blocker | T6 | applied (round 1) | no change needed |
| round 2: part-E9 blocker 3 | blocker | T7 | applied | AC5 runnable text |
| round 2: part-E9 langfuse-sync | fix | T7 | applied | Step 9. This replaces the round 1 "not applied" |
| round 2: part-E9 T10 load_step | fix | T10 | applied | Step 4; AC4 (consequence) |
| round 2: part-E9 T11 | fix | T11 | applied | AC6 and step 6; round 1 frontend text removed; backend run id text stays |
| round 2: moves.md D1, D2, D3, D5, D10, T7 AC5 | - | moves.md | not changed | D1 to D5 have no row in moves.md; rows e8-w3#13 (D10) and e8-w2#6 (T7 AC5) already point to the right criteria |

## Open points (not changed)
- moves.md row moves-e8-w3#14 still quotes "committed and reverted in the PR pair" (the text of the source criterion).
- T3 step 6 and AC9 use `ledger_export export --key` and `mtd --key`: E2-T13 must build both options.
