FAIL (RED)

# Merged verdict: E4, E5, E6, E9 and N/moves.md (step replan-check, attempt 1)

`<ruling>` in the last line of the three part files = a28217449caaea013.

| part | file | blocker | fix | nit | checker |
|---|---|---|---|---|---|
| E4-E6 (31 tickets, 3 epic.md) | part-E4-E6.md | 1 | 8 | 4 | a7c0582a67544bfd3 |
| E9 (11 tickets, epic.md) | part-E9.md | 3 | 9 | 7 | a5363a2f187bb0c86 |
| moves (101 rows) | part-moves.md | 3 | 3 | 5 | ac0cd30f28cdd8e25 |
| total, duplicates counted once | | 7 | 20 | 16 | ruling: a28217449caaea013 |

**For the writer: text under "## Rulings" replaces the text of the same row in the table above it.**

## Blockers
1. E6-T7:24: no footer class for S1 fund filings or the synthetic firm documents, so their citations are dropped. Also touches E3-T9, E4-T2, E4-T4, E4-T5, E4-T6, E4-T10, arch 08 8.8. (part-E3.md also reports licence classes: apply one set of names.)
2. E9-T5:24,34,35,54,55: `deploy-backend.yml` / `deploy-frontend.yml` get inputs that no ticket builds. Use `deploy-demo.yml`.
3. E9-T6:32: same defect.
4. E9-T7:53 (AC5): `env-down` cannot be dispatched with prod credentials.
5. D1, E9-T3: the live tenant budget check is in no E9 criterion.
6. D2, E9-T3: the check that the Langfuse unit counter persists is in no E9 criterion.
7. D3, E9-T7: the check of metric names and alarms on prod is in no E9 criterion.

D1 to D3 come from old exit criteria in the E8 epic.md. They are not rows of N/moves.md; add them there.

## Rejected or replaced
- part-moves.md row 75 "proves: yes": REJECTED. The criterion cannot be run (blocker 4). Corrected totals for the 101 rows: 95 proved, 5 partly (2, 9, 16, 69, 97), 1 not proved (75).
- part-E9.md, pointers of E2-T14, E2-T16 and E3-T11 as lost live checks: REJECTED. They are dangling pointers (nit).
- part-moves.md D1 option "move to the CI list": REJECTED. It would lose a live check.
- part-moves.md D11: duplicate of the E9-T2:49 fix, counted in part-E9.md.

## Defaults that the boss should know (each is marked ASSUMPTION; a writer can apply them)
- E9-T11 AC6: the failed frontend release is proved by a unit test, not live.
- E9-T7 AC5: the prod guard is run directly, not through the workflow.
- E9-T10: a second PR (1b) for `load_step=L2`.
- E9-T3 7b: one drill row in the ledger puts a firm at its budget.
- New licence classes `sec_filing` and `synthetic`, with their footer texts.

## Not checked
- The fix and nit rows that have no line under "## Rulings" have one checker only.
- D1 and D4 commands were compared with ticket text only; S3 permissions for `ledger/drill/` are not verified.
- The local `check_plan.py` and `links.py` were not run. New `depends_on` keys make a new run necessary.
- GitHub issues, anchors, web facts; arch files outside the cited sections.
