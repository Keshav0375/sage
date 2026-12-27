# tickets-fix-b: E8 findings

Line numbers are all changed lines of the file (several findings can share a file). Paths: context/finadvisor/epic/E8-observability/tickets/.

| id | files:lines | status |
|---|---|---|
| O1 | E8-T23:22-23,27-30,32,39-40,46-47 | FIXED. `switch` input, both modes of name/delete, drill paragraph, criteria, runbook line |
| O2 | E8-T19:24,40 | FIXED. Item 2 says images are found through the `jobs` definitions |
| O4 | E8-T5:22,42 | FIXED. Migration and criterion. The arch 05 `fa_worker` row is not mine (arch/) |
| O5 | E8-T25:23,25,28,30,43,46-47 | FIXED. E2-T2 note "never set in AWS" belongs to the other writer |
| O7 | E8-T13:22,33 | FIXED |
| O8 | E8-T20:28,40 | FIXED |
| O9 | E8-T22:24,26,38 | FIXED. Workflow passes `cutover` only when true, so false input cannot override the committed value |
| O10 | E8-T23:22-23,27-30,32,39-40,46-47; E8-T9:27 | FIXED. Grant in E8-T23 with criterion; E8-T9 points to it |
| O11 | E8-T3:22,33; E8-T15:33,46; E8-T16:44,54 | FIXED. No APP_PROFILE left in E8 |
| O12 | E8-T25:23,25,28,30,43,46-47 | FIXED |
| C1 (E8-T25) | E8-T25:23,25,28,30,43,46-47 | FIXED |
| C9 | E8-T12:29-30,46 | FIXED |
| S5 | E8-T10:6,8 | FIXED. plan.md table differs until rewritten |
| S6 | E8-T10:6,8 | FIXED. plan.md table differs until rewritten |
| S7 | E8-T12:29-30,46 | FIXED |

Not done by order: O3 and `ERASURE_HASH_SALT` (E8-T13).

Scripts (no --write): check_plan.py exit 1; its two FAILs are E8-T10 plan.md row (S5, S6) and "publish-diff content current: stale" (needs --write after all writers finish). links.py exit 0, 0 broken.
