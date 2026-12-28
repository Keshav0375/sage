# Writer brief A2: E4, E5, E6, arch 08 8.8

This is an edit job on existing tickets, not a new breakdown. Apply given text. Do not redesign, rewrite or tidy anything else.

N = /Users/keshav/Projects/sage/memory/workflows/wf-20261227-1442-bb19
C = /Users/keshav/Projects/sage/context/finadvisor

**Your files (only these):** C/epic/E4-data-platform/**, C/epic/E5-evaluation-llmops/**, C/epic/E6-safety/**, C/arch/deep-dive/08-security-and-privacy.md section 8.8 only.
Do not touch E2, E3, E7, E8, E9, any other arch file or section, epic/plan.md, epic/README.md, ticket-renumber.md: other agents edit there now. No file rename, no change of `key`, `issue`, `status`. No git writes, no GitHub, no AWS, no change in the FinAdvisor repo.

**First:** `mkdir -p N/review/before-fix/arch-A` and copy C/arch/deep-dive/08-security-and-privacy.md there (the checker compares with it). The epics are already saved in N/review/before-fix/epic.

**Read:** N/review/rulings.md (it wins over the reports), then N/review/part-E4-E6.md in full, and in N/review/part-E3.md only the two rows that name E4-T10 (the `llm_egress_ack` blocker and the "mock login signs for one fixed seeded user" row). Read a ticket only around the lines you change.

## Rows to apply
1. part-E4-E6.md: every row, for E4, E5, E6 files. The E8-T5 part of the E5-T12 row belongs to group B.
2. The licence row (E6-T7 blocker) is CHANGED by ruling "E4, E5, E6, 1": six classes, not five: `us_gov`, `eu_consolidated_ccby`, `esma_transformed`, `ogl`, `synthetic` ("Synthetic demo document, not a real firm document", ASSUMPTION), `sec_filing` ("Public filing from SEC EDGAR, written by the fund, not by the SEC", ASSUMPTION). Another writer puts the same strings in E3-T9, so copy them exactly.
   - E6-T7: class list, count of strings ("all six strings"), criteria and tests. Keep the text about "the other three" correct in meaning after the two additions.
   - E4-T10:21: `licence_class` `synthetic`. E4-T6:21: `licence_class` `sec_filing` in place of "public-domain"; do not add the `us_gov` ASSUMPTION text of the report.
   - Arch 08 8.8: class list with both new classes, marked ASSUMPTION, and any count there.
   - Grep E4, E5, E6 for other places that give a class or a count of classes, and correct the ones the ruling makes wrong.
3. E4-T10 line 21 gets three changes together, once: `licence_class` (above); the firm ids `00000000-0000-7000-8000-000000000011`, `...012`, `...013` with `idp_sub` `seed-firm-<n>-user-<m>` (text in part-E3.md); and the `llm_egress_ack` sentence (text in part-E3.md). Also the additions to the `test_seed_users` and `test_seed_budgets` criteria.
4. E5-T12: `unit_budget_ok()` as written in the row.

## Rules
- You have no Edit tool. Use one Python script (in /private/tmp/claude-501/s/450168246760/scratchpad/w2/) that does literal replaces and asserts that the old text is found exactly as many times as expected. Never rewrite a whole ticket.
- Line numbers can be off by a few: find the text. If the old text is not there, do not guess: list the row as "not applied" with the reason.
- A new `depends_on` entry must have a lower number than the ticket itself.
- If two rows touch the same line, both must be there at the end.
- If a row leaves a contradiction that no row covers, do not fix it: list it under "Seen, not changed".
- Plain English, active voice, short sentences.
- At the end run `diff -r` of your three epic folders against N/review/before-fix/epic and read it once against your row list.
- Stop before $2.50.

## Output
N/review/fix-A-2.md: a table with one line per row (report, row, ticket, applied / not applied with reason), then "Seen, not changed".
Return at most 12 lines: counts, not-applied rows with reasons, "Seen, not changed" items.
