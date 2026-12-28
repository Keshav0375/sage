# Independent ticket check (step replan-check): rules for each checker

You did not write these tickets. Find real defects. Do not edit product files.

## Inputs
- `context/finadvisor/` = C. Workflow folder = N (`/Users/keshav/Projects/sage/memory/workflows/wf-20261227-1442-bb19/`).
- `N/review/E<n>.diff`: for each ticket of epic n, old text (commit 1d753c1, keys already changed to the final keys) against the text now. `-` = removed, `+` = added. Read this first; open the ticket for each defect you suspect. A `NEW` ticket: read the file.
- Decision: `C/library/research/r6/decision-v3.4-build-first-demo-last.md` (main part and both addenda; its ticket keys are before the last renumbering, map in `C/epic/ticket-renumber.md`, section v3.4).
- Design: `C/arch/deep-dive/14-delivery-workflows.md`, `15-*.md`, `16-*.md`, `17-frontend.md`.
- `N/moves.md`: each live check that moved to E9. **Its owner keys are the 147-ticket keys, before the split**; E9 keys are final. E2-T3..T16 there = now E2-T4..T17; E7-T14..T20 = now T15..T21; E7-T21..T23 = now T23..T25; E2-T2, E7-T13, E7-T20 there are now split in two (second halves E2-T3, E7-T14, E7-T22).

## Checks for each ticket
1. **Nothing lost.** Each removed requirement or criterion is still in this ticket, in the other half of a split, in another named ticket, in an E9 criterion, or the decision removes it.
2. **Closes on tests.** No criterion of E2 to E8 needs a deployed AWS env (allowed: spikes E4-T1, E7-T1, E7-T2, E8-T1; E5 real OpenAI through local Kong). `terraform plan` tests with no credentials are fine. GitHub settings are fine.
3. **Tests named.** A code ticket names unit tests, and integration tests where it touches the database, Valkey, Kong, HTTP or a workflow. Each acceptance criterion can fail and names its test or its proof.
4. **Agrees with decision and design.** Names, paths, limits, workflow files, gate names, module rules, inputs.
5. **Order.** It uses nothing that only a later ticket builds. `depends_on` has each ticket whose output it uses directly.
6. **References.** A key in the text names the ticket that really does that work (keys were renumbered by script).
7. **Buildable.** One person can build it without a guess. ASSUMPTION marks are allowed. Contradictions inside a ticket are defects.

Not defects: style, wording, English level, an ASSUMPTION that is marked, tickets with status done, frontmatter `branch` names.

## Report
Write `N/review/<your part>.md`: one table row for each defect: `| severity (blocker/fix/nit) | ticket file:line | defect | evidence (file:line or quote) | exact text change |`. Then the list of tickets that you read in full or by diff. Say what you did not check. First line: PASS or FAIL.
