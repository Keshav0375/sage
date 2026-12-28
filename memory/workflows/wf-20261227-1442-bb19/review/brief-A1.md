# Writer brief A1: E2, E3, arch 17.13

This is an edit job on existing tickets, not a new breakdown. Apply given text. Do not redesign, rewrite or tidy anything else.

N = /Users/keshav/Projects/sage/memory/workflows/wf-20261227-1442-bb19
C = /Users/keshav/Projects/sage/context/finadvisor

**Your files (only these):** C/epic/E2-llm-gateway/**, C/epic/E3-spa/**, C/arch/deep-dive/17-frontend.md section 17.13 only.
Do not touch E4 to E9, any other arch file, epic/plan.md, epic/README.md, ticket-renumber.md: other agents edit there now. No file rename, no change of `key`, `issue`, `status`. No git writes, no GitHub, no AWS, no change in the FinAdvisor repo.

**First:** `mkdir -p N/review/before-fix/arch-A` and copy C/arch/deep-dive/17-frontend.md there (the checker compares with it). The epics are already saved in N/review/before-fix/epic.

**Read:** N/review/rulings.md (it wins over the reports), then N/review/part-E2.md and N/review/part-E3.md in full. Read a ticket only around the lines you change.

## Rows to apply
1. part-E2.md: every row whose file is in E2, except the REJECTED row. The rows for E7-T4 and E9-T1 are for group B. The parts about plan.md are "not applied: the boss regenerates plan.md"; list them, also plan.md:256, which is prose and not a table row.
2. part-E3.md: every row part whose file is in E3 (also E3-spa/epic.md:8). Parts for E4, E7, E8, E9 files belong to others. The E3-T12:32-33/41/48 blocker row is REPLACED by ruling "E3, 1": no change in `backend/src/config.py`.
3. Ruling "E3, 1" in E3-T12: the Compose text, the `local-auth.env` value, `cognito.domain` and the new criterion, as the ruling quotes them. Name `test_local_auth_env` in the Tests part too. Then grep all E3 files for `http://mock-login` and for a separate port or network of `mock-login`, and correct each leftover that contradicts the ruling. A container with `network_mode: "service:api"` has no `ports` or `networks` of its own.
4. Ruling "E3, 2": `MOCK_LOGIN_TENANT_ID` and `MOCK_LOGIN_SUB` in E3-T12 (text in part-E3.md).
5. Arch 17.13: one or two sentences that say the same as ruling "E3, 1"; correct text there that contradicts it.
6. Ruling "E4, E5, E6, 1" in E3-T9: the typed map `licence.ts` and its test have six classes: `us_gov`, `eu_consolidated_ccby`, `esma_transformed`, `ogl`, `synthetic` ("Synthetic demo document, not a real firm document", ASSUMPTION), `sec_filing` ("Public filing from SEC EDGAR, written by the fund, not by the SEC", ASSUMPTION). Correct each count that this makes wrong, in all E3 files. Another writer puts the same strings in E6-T7, so copy them exactly.
7. part-E7a.md row E2-T2:45: `(E2-T4, E3-T1, E5-T1, E7-T5)` -> `(E2-T4, E3-T1, E5-T1, E7-T3)`.
8. part-moves.md D12 and part-E2.md epic.md:92 are the same line: use the part-E2.md text; list both rows.
9. In E3-T11:40 both replacements apply: "(deploy, E7)" -> "(E7-T13)" and "the dashboard query (infra)" -> "the dashboard query (E8-T3)".

## Rules
- You have no Edit tool. Use one Python script (in /private/tmp/claude-501/s/450168246760/scratchpad/w1/) that does literal replaces and asserts that the old text is found exactly as many times as expected. Never rewrite a whole ticket.
- Line numbers can be off by a few: find the text. If the old text is not there, do not guess: list the row as "not applied" with the reason.
- A new `depends_on` entry must have a lower number than the ticket itself.
- If two rows touch the same line, both must be there at the end.
- If a row leaves a contradiction that no row covers, do not fix it: list it under "Seen, not changed".
- Plain English, active voice, short sentences.
- At the end run `diff -r` of your two epic folders against N/review/before-fix/epic and read it once against your row list.
- Stop before $2.50.

## Output
N/review/fix-A-1.md: a table with one line per row (report, row, ticket, applied / not applied with reason), then "Seen, not changed".
Return at most 12 lines: counts, not-applied rows with reasons, "Seen, not changed" items.
