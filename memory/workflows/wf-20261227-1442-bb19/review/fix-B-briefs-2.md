# Group B, round 2 (step replan-fix). New boss rulings.

rulings.md has a new last section "Update 19:25". It wins over everything above it. It points to the new sections "## Rulings" in part-E9.md and part-moves.md (N/review/). Those texts replace the older rows on the same subject. Read these three sections in full.
Change the files that you already edited to the new texts. Add or change the rows in your log (mark them "round 2"). The Common part and rules of fix-B-briefs.md still hold. Text added in round 1 only because of a replaced ruling must go away.
"Consequence" below means: another line of the same ticket must agree with a ruling. Log it as "consequence".

## Writer E7
1. arch 14.5 row 1f: the exact text of part-E9.md "New defects" (`manifest`, `scope`; `frontend_sha` (frontend side)).
2. E7-T5 "Live run" pointer: "Live run: none (tests of this ticket)." as in the last row of part-E9.md.
3. arch 16.3 and arch 14.6 step 3: "E7-T23 proves `skip_destroy`" -> owner E9-T5 for the live proof, in both places (ruling E7 item 4; the 14.6 line is a consequence). Leave the other E7-T23 mentions.

## Writer E8
1. E8-T23 item 4: exact text of part-E9.md "T7 `langfuse-sync.yml`": after "`--check` once a week." add "`workflow_dispatch` runs the sync, then `--check` (ASSUMPTION)." Remove your round 1 sentence on the same subject. Keep the criterion and test that check the triggers.
2. D1 stays live: undo the move of the tenant budget sentence to the CI list in the E8 epic.md. The live-check text there names E9-T3 AC14 (tenant budget) and E9-T3 AC13 (unit counter). Keep the other accepted rows for that text (D3, D5: E9-T7 AC23 etc.).
3. E8-T24 item 7 (consequence of ruling T10): "committed and reverted in the PR pair of item 4" -> "set by its own PR 1b after the L1 test and reverted by PR 2 (E9-T10)". Check item 4 of the same ticket for a contradiction and report it; do not change it.

## Writer E9
1. E9-T1 step 4: seed command `python -m src.seed` (ASSUMPTION); set `E2E_QUESTION` there. The part-E3.md mock-user text stays.
2. E9-T3: new step 7b, AC13, AC14 (D1, D2) and the new D4 text for step 6 and AC9. AC1 to AC12 keep their numbers. If round 1 put another text at AC13, the new text wins. Check that step 6, 7, 7b and the last `env-down` read in the right order, and that the last `env-down` occurs once.
3. E9-T5: blockers text of part-E9.md with changes (a) and (b), and line 24. Remove "Merge a small commit ..." from round 1. The newer build is the extra `env-up` run with `env_id=<d4>`.
4. E9-T6 step 7; E9-T7 AC5 (new runnable text, exact); E9-T7 step 9 (`gh workflow run langfuse-sync.yml`).
5. E9-T10 step 4: exact new text. Consequence: AC4 "committed and reverted in the PR pair" -> "set by PR 1b, reverted by PR 2".
6. E9-T11 AC6 and step 6: exact new text. The backend run id text of the report stays.
7. moves.md: if a row describes one of the changed checks (D1, D2, D3, D5, D10, E9-T7 AC5), make its E9 ticket and criterion number correct. Log each changed row.
