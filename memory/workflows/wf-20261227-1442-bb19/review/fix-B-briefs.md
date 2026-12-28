# Group B writer briefs (step replan-fix)

N = /Users/keshav/Projects/sage/memory/workflows/wf-20261227-1442-bb19/
C = /Users/keshav/Projects/sage/context/finadvisor/

## Common part (all three writers)
goal: Every accepted review row that touches YOUR files is in the files, word for word, with nothing else changed.
done-when: your log lists every row for your files from every report (applied / not applied with reason), and a diff against the baseline shows only those changes.

This is an EDIT task, not a ticket-writing task. Do not redesign, rewrite or tidy.

1. First copy your baseline files named below, unchanged (skip if they already exist).
2. Read N/review/rulings.md fully. It wins over the reports. Your sections are named below.
3. Collect all rows for your files. Read your main reports fully. In all other N/review/part-*.md, grep for your epic key and file names and read the matching rows in full. A row can name several files: take only the part for your files. Rows marked REJECTED or listed as unconfirmed are not applied. In part-moves.md the table "All 101 rows" is a check list; the edits are in "Defects".
4. Apply each row's "exact text change". Line numbers can move: find the text. If the old text does not exist, do not guess: log "not applied" with the reason. If two rows change the same line, merge them so both are there. You have no Edit tool: use a python3 script with exact string replace that asserts the old text occurs exactly once.
5. When a change moves a step, a command or a criterion number, check that cross-references inside the same ticket ("step 3", "AC5") stay correct.
6. Diff against the baseline and confirm that each changed hunk belongs to a row.

Log format, one table row per review row, also for rows already satisfied: `| report:row or line | severity | file | applied / not applied | what changed, or the reason |`. End with counts.

Rules: other agents edit other files at the same time: touch only your files. Never edit epic/plan.md, epic/README.md, ticket-renumber.md, arch 08, arch 17. Do not rename files. Do not change frontmatter `key`, `issue`, `status`. A new `depends_on` entry must have a lower number than the ticket. No git writes (git diff is fine), no GitHub, no AWS, nothing in the FinAdvisor repo. Plain English, active voice, short sentences.
Stop before $2.50 of cost; then hand back what you have and say exactly what is open.
Return at most 12 lines: counts; each not-applied row with its reason; conflicts between reports and rulings; rows that also need a change in a file you do not own; log path.

## Writer E7
Files: every file in C/epic/E7-infra-and-delivery/ ; C/arch/deep-dive/14-delivery-workflows.md ; C/arch/deep-dive/16-everything-as-code.md
Log: N/review/fix-B-E7.md
Baseline: N/review/before-fix/epic/ exists; copy the two arch files to N/review/before-fix/arch-B/
Main reports: part-E7a.md, part-E7b.md (tables and "Reviewer ruling").
Grep the others for: `E7`, `14-delivery`, `16-everything`, `arch 14`, `arch 16`, `14.`, `16.`
Rulings: "General"; "E3" item 3; "E7" items 1 to 5; "E9" item 2 (arch 14.5 row 1f). Write the small extra text exactly as the ruling says (E7-T12 fallback headers and its test name, E7-T4 ASSUMPTION, E7-T14 job `report-env`).

## Writer E8
Files: every file in C/epic/E8-observability/
Log: N/review/fix-B-E8.md
Baseline: N/review/before-fix/epic/ exists.
Main report: part-E8.md. Skip its rows for E9 and E7 files (other writers have them).
Grep the others for: `E8`
Rulings: "General"; "E3" item 4; "E8" item 1; "E4, E5, E6" item 3 (E8-T5); "E9" item 4 (E8-T23 `workflow_dispatch`, sync, `prod` approval, test checks the triggers); "E9" item 7 (D1 sentence to the CI list of the E8 epic, and each D row that names an E8 file).

## Writer E9
Files: every file in C/epic/E9-end-to-end-demo/ ; N/moves.md
Log: N/review/fix-B-E9.md
Baseline: N/review/before-fix/epic/ exists; copy N/moves.md to N/review/before-fix/moves.md
Main reports: part-E9.md (table, "Extra points" rows marked "no", the cost nit), part-moves.md section "Defects".
Grep the others for: `E9`, `moves`
Rulings: "General"; "E3" items 1 and 2 (E9-T1: mock login at `http://localhost:9100`, `MOCK_LOGIN_TENANT_ID`, `MOCK_LOGIN_SUB`); "E8" item 2; "E9" items 1 to 8 except the parts for E2, E7, E8 and arch files. The E9 rulings hold extra text that is not in the reports (E9-T5 step 8, E9-T11 AC6, E9-T10 PR 1b): write exactly that.
