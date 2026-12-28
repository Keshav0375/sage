# Writer brief A3: update to the 19:25 rulings (E2 to E6, arch 08 8.8)

The section "Update 19:25" of rulings.md wins over all older text. Read it, and the "## Rulings" section of part-E4-E6.md (lines 39-55). The first round applied older text; change it to the text below. Same rules as brief-A2.md (literal replaces with an assert on the count, no Edit tool, no deletes, no git, nothing outside the files named here). You own E2, E3, E4, E5, E6 files and arch 08 8.8 for this round; the first E2/E3 writer is done.

First: copy the present E2 to E6 epic folders and arch 08 to N/review/before-fix/round-A3/ (new folder).

1. **Licence strings.** The two new classes keep their names; the strings change to exactly:
   - `sec_filing` = "Source: SEC EDGAR, filed by the fund. Not investment advice."
   - `synthetic` = "Synthetic demo document. Not a real firm document."
   Both keep the ASSUMPTION mark (names and strings).
   - E6-T7: class list as in "Rulings"; "all six strings"; "the others carry a short attribution line (ASSUMPTION: ...)" as in "Rulings". Criteria and tests agree.
   - E3-T9: the `licence.ts` map and its criterion use the same two strings.
   - E4-T10:21: "`licence_class` `synthetic` (the drill document too)".
   - E4-T6:21: "`licence_class` `sec_filing`".
   - E4-T2:26, E4-T4:21, E4-T5:21: name the literal values `us_gov`, `eu_consolidated_ccby`, `ogl` where the ticket sets the class. Use only the value(s) that fit the sources of that ticket.
   - Arch 08 8.8: "`sec_filing` (S1) and `synthetic` (firm documents)", ASSUMPTION; if the strings are there, use the new ones.
   - At the end grep E2 to E6 and arch 08 for the old strings ("not a real firm document" after a comma, "Public filing from SEC EDGAR"): no hit.
2. **E4-T9 quarantine row:** after the sentence of the first round add "The wrapper sets `app.tenant_id` to `PUBLIC_TENANT_ID` for this insert."
3. **E4-T10 seed command:** name it `python -m src.seed` (ASSUMPTION) where item 3 builds the seed command. Do NOT add "Point the `local-auth` user ..." of part-E9.md:105 (rejected by the update).
4. **E3-T13:29** add: "In this mode the question is `E2E_QUESTION` (ASSUMPTION; default a question that the first firm's documents answer) and `no_script_injection` is skipped."
5. **"Live run" pointers** (part-E9.md:107):
   - E2-T13:62 -> E9-T3 (already done in round 1; check).
   - E4-T10:27 "E9-T2" -> "E9-T1".
   - E2-T14:38, E2-T16:39, E3-T11:41, E4-T7:34, E6-T5:27 -> "Live run: none (tests of this ticket)". This replaces the round 1 text of E2-T14 and E2-T16. In E2-T14 the fact that the alarm `fa-valkey` is E8-T16 may stay as its own sentence.

## Output
Append a table "Round 2 (update 19:25)" to N/review/fix-A-2.md with one line per changed file (point, ticket, applied / not applied with reason), and in fix-A-1.md mark the rows of E2-T14, E2-T16 and E3-T9 "applied, then replaced in round 2 (fix-A-2.md)". Then create N/review/fix-A.md that holds both tables in full (title, then the content of fix-A-1.md and fix-A-2.md).
Return at most 10 lines: counts, not-applied rows with reasons, anything "Seen, not changed".
