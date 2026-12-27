VERDICT: FAIL (strictly, check 7 only: 2 documentation example values, both already there before the publish). Checks 1-6 PASS: the publish matches the files.

Script (read-only, not from publish_v33.py): /private/tmp/claude-501/s/450168246760/scratchpad/verify/v.py
Data: 130 ticket files, 9 epics; 451 repo issues (110 open); 140 board items; backup 419 issues, 109 items.

| Check | Result | Count | Differing keys |
|---|---|---|---|
| 1a every file has an issue number that is live | PASS | 139 | none |
| 1b numbers unique | PASS | 139 | none |
| 1c new against backup = 32 = map section 2 | PASS | 32 of 130 | none |
| 1d old numbers = map section 1 | PASS | 98 | none |
| 2a titles | PASS | 139 | none |
| 2b no two OPEN issues share a key | PASS | 110 | none |
| 3 body contains file body (status not done) | PASS | 109 | none |
| 3 Depends on = depends_on, right numbers | PASS | 109 (tickets) | none |
| 3 Architecture links = arch_refs | PASS | 109 | none |
| 3 plan file link is current path | PASS | 109 | none |
| 3 no "#NEW" / "Text follows." | PASS | 109 | none |
| 3 epic ticket list, number order | PASS | open epics | none |
| 4 parent = epic (E1-T8 #409 under E5); epics have no parent | PASS | 130 + 9 | none |
| 4 sub-issue order E2..E8 | PASS | 14,6,11,13,7,24,27 expected | none (#377 last in E2; E1-T8 first in E5, left out of the order) |
| 5 one board item per file issue | PASS | 139 | none; the 140th item is closed #377 (was on the board before) |
| 5 Task ID, Epic, Phase, Size, Estimate, Level, Lane, Priority (status not done) | PASS | 109 | none |
| 5 Status of old items unchanged | PASS | 108 (109 less #364) | none |
| 5 new items Ready | PASS | 32 | none |
| 5 done tickets/epics fields unchanged | PASS | 30 | none |
| 6 #364 [Removed], CLOSED (not planned), no parent, off board | PASS | 1 | none |
| 6 done + E2-T1 kept key and number; #473 In progress | PASS | 31 | none |
| 7 email address | FAIL | 139 bodies, 1 hit | E0-T8 #9: `jane@example.com` |
| 7 key-like string | FAIL | 139 bodies, 1 hit | E0-T14 #15: `AKIAIOSFODNN7EXAMPLE` |
| 7 AI attribution line | PASS | 139 | none |
| 7 bare @name outside backticks | PASS | 139 | none |

## Evidence on the two fails
- Both are public dummy values (example.com domain; the AWS documentation example key), not a person's data or a secret.
- #9 and #15 are done and CLOSED; their live body and title equal publish-backup/issues.json. The publish did not add them.
- ASSUMPTION: reported as FAIL because check 7 has no exception for dummies. Editing them is the orchestrator's call; no action looks needed.

## Note (not a failed check)
- E1-T8: file says `status: done`, but #409 is OPEN and the board says Dev complete. Its body is unchanged from the backup and says it stays open until E5-T10 closes it. It is the only file/GitHub state mismatch. Board: Epic "E5 Evaluation and LLMOps", Lane L-RAG, unchanged.

## Not checked
- Bodies of the 30 done files against the files (excluded by the check), E1-T8 included; only compared with the backup.
- That the arch anchors and plan links resolve on github.com (files are uncommitted or may be unpushed); only the URL strings were compared.
- Labels, milestones, Start/Target date, Iteration; comments on issues; issues outside the 139 (except #364, #377, open-key duplicates).
- Text of a body outside the file body and the Depends on / Architecture / Tickets / Plan file parts (extra stale text would only be caught by checks 3 placeholder and 7).
- Phase rule source is plan.md section 2, Lane is section 1; epic Phase came from epic frontmatter.
