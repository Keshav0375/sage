# replan-e9: common rules for W1, W2, W3, W4

Root: /Users/keshav/Projects/sage. N = memory/workflows/wf-20261227-1442-bb19. E9 = context/finadvisor/epic/E9-end-to-end-demo.

## Inputs (read only the parts you need)
- context/finadvisor/library/research/r6/decision-v3.4-build-first-demo-last.md: both addenda are binding.
- N/content-rules.md (ticket format and wording), N/ci-rules.md (workflows), N/frontend-arch.md (separate frontend).
- Workflow names: table "Old name -> new name" in context/finadvisor/arch/deep-dive/14-delivery-workflows.md. Use only new names.
- The 10 source move files, and only these: N/moves-E4.md, moves-E5.md, moves-E6.md, moves-e2.md, moves-e3.md, moves-e7a.md, moves-e7b.md, moves-e8-w1.md, moves-e8-w2.md, moves-e8-w3.md. (The files moves-e2-w*, e3-w*, e7a-w*, e7b-w* are older parts: do not use them.)
- Old text of a ticket: `git show 1d753c1:<old path>`. Old path: N/ticket-map.md and context/finadvisor/epic/ticket-renumber.md. Git is read only.

## Ownership
W1 = E9-T1, T2, T3. W2 = E9-T4, T5, T6 and epic.md. W3 = E9-T7 to T11. W4 = plan.md, README.md, the v3.4 table of ticket-renumber.md, N/moves.md.
Edit only your files. Do not edit a ticket of E2 to E8: report a needed change as an open point.
No git writes, GitHub, AWS or product code. No attribution lines. Do not add a new ticket or renumber one.

## Row ids
A move row = one data row of a table in a source file (not the header, not the separator).
Its id is `<file name without .md>#<n>`, n = position in the file, from 1, over all tables in that file. Example: `moves-e7a#4`.

## What each E9 ticket must have
1. Frontmatter as it is now (keep the keys; correct `size` S or M and `depends_on`: only earlier tickets).
2. `## Summary`: 2 to 4 lines.
3. `## Description`: numbered steps with the exact commands or workflow dispatch, who starts each step (Keshav, CI, schedule), a cost note, and what to do when a step fails: stop, open a fix PR with a regression test in the epic that owns the code, run the step again.
4. `## Tests`: the scripts it uses, by path and owner ticket, or "none" with the reason.
5. `## Acceptance criteria`: numbered `- [ ] AC<n>: ` lines. Each has a command or check with its expected result, and the proof to keep (run link or report file). If N/content-rules.md gives another format for the lines, that format wins.
6. Links to the exact arch sections, in the format the E2 to E8 tickets use.
E9 writes no feature code, no test code and no workflow code. If a script is needed, name the ticket that owns it. If no ticket owns it, report it as an open point.
Smoke code (smoke.py, login.py, questions, _smoke.yml) belongs to E7-T21. E9-T2 only runs it.
E9-T1 to T6 = the demo. E9-T7 to T11 = production, paid. The text says the demo does not wait for T7 to T11.

## Map file (W1, W2, W3)
Write N/moves-map-w<k>.tsv, no header, tab-separated: `row id`, `E9 ticket`, `criterion (AC<n>)`.
Every row that names one of your tickets has a line. A row that names two tickets has one line for each.
Keep the numbers and commands of the row in the criterion. A row that does not fit your tickets: do not drop it; report it as an open point.
