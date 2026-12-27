# Arch fix, group c

| id | files changed | FIXED or OPEN + reason |
|---|---|---|
| B1 (12) | 12 (12.13 edge test) | FIXED |
| B9 (DL) | decision-logs (ADR-074: smoke check) | FIXED |
| B11 | 12 (12.2 turn rules) | FIXED. 04-1 note 2 and 04 4.13 already agree, not changed |
| M1 (DL) | decision-logs (ADR-070); also 02, architecture.md | FIXED |
| M3 | decision-logs (ADR-069) | FIXED |
| M5 | decision-logs (ADR-071) | FIXED |
| M6 | 04 4.5, 11 | FIXED |
| M9 (not in my list; old statement in group c) | 03, 04 4.1 and 4.2 | FIXED |
| M10 (fuse keys) | 12 (12.10, names from 08 8.11) | FIXED |
| M11 | 02 2.5 | FIXED |
| M12 (13) | 13 (13.7), decision-logs (ADR-073) | FIXED |
| M15 | 07 | FIXED |
| M21 (12) | 12 (12.10) | FIXED |
| M23 (04) | 04 4.1 | FIXED (link to 08 8.3, which names the group) |
| M24 (ADR) | none | No ADR lists the `/llm` error alarm (ADR-071 lists only healthy < 2) |
| M32 (04, 12) | 04 4.1 and 4.5, 12 (12.2 row 3) | FIXED. The key header owner is in 06 (group b) |
| third set: ADRs | decision-logs (ADR-077, 074, 073, 071, 075) | FIXED |
| old stack and destroy lists | decision-logs, architecture.md, 04 4.2 and 4.7, 04-1 flow 4 | FIXED |
| decision-v3.3 section 12 | item 6 added | FIXED |

No B12 rule ("usage is missing") is repeated in 12, 12-1 or 04.
Changed anchors: none. `state.md`: one sentence on the failed check.
Also in ADRs, to agree with other groups' fixes: B8 (ADR-071, old parameter stays), M14 (ADR-073), M30 (ADR-075, port 8001).
Open points: ADR-074 links 15.6 for the order; group a must give 15.6 the same order (not yet changed when I read it). The dispatch order "bootstrap -> infra -> ... -> frontend" in architecture.md and 11 names workflows, not stacks, so it stays.
