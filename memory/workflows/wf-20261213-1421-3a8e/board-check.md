Verdict: FAIL
B1 PASS: 9 epic + 95 ticket files all have `issue:`; every issue exists, title carries the key, appears exactly once among the 104 non-archived project items; no extra items (104 = 9 + 95).
B2 PASS: all 95 tickets have `parent` = their epic's issue (E0 #1, E14 #354 ... E21 #361); epics have no parent.
B3 PASS: Status, Size, Epic, Lane, Level and Phase match for all 104 items (Phase per plan.md section 2; unlisted tickets default to phase 1).
B4 PASS: done tickets closed, all others open (91 open issues in the repo, all v3).
B5 FAIL (11, all minor): no open v2 issue and no other open issue. 11 v2 spike tickets are closed as COMPLETED without an ADR-053 comment (map decision "close"; they were done in v2): see list.
B6 PASS: 5 phase views (filter phase:"Phase N ..." level:Task) and 9 Lane L-* views (filter lane:L-X level:Task) are correct. Note (accepted): Roadmap and Epics & phases grouping not set by API.

Notes (not failures)
- Board has no Blocked status option; E9-T1 (file status blocked) is Backlog. Status options: Backlog, Ready, In progress, In review, Done.
- Tickets not in plan.md section 2 and put in phase 1: 12 done E0 tickets (T1-T7, T9-T12, T15, not slice 1, status done) and E8-T1 (done). All other phase-1 tickets are Slice 1 = yes. No other flagged.
- E8-T1 file size is "-"; board Size = S (set by the board step). Epics have no Size.
- Epic E0 Phase on board = "Phase 0 Spikes" (file phase 0 "Foundation"); E14-E21 epics = Phase 1.
- Epic keys in the board Epic field are "E0 Foundation" etc.; matched by key prefix.
- Only v2 map rows with no v2 issue file are the 18 kept keys (E0-T1..T15, E2-T5, E8-T1, E9-T1), all v3 issues.
- Counts: map rows 315; v2 issues checked 310 + 104 v3 = 414 repo issues.

Failing items and fix
B5, closed COMPLETED, no "ADR-053" comment (v2 key #issue):
E2-T1 #39, E2-T2 #40, E2-T3 #41, E2-T4 #42, E2-T10 #48, E11-T1 #258, E11-T2 #269, E11-T3 #279, E12-T1 #286, E12-T2 #297, E12-T3 #307.
Fix: add one comment to each ("Retired from the v3 plan, ADR-053; v2-ticket-map decision: close; work done in v2 kept as history"). Leave state COMPLETED (the work was done and merged; re-closing as NOT_PLANNED would misstate it), or accept this as intended and mark B5 PASS.
Script: /private/tmp/claude-501/s/605755496091/scratchpad/check.py (data: items.json, issues.json, proj.json).
