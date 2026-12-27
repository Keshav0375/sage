# design step plan (coordinator)
| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| design-P1 | researcher:solution-architect (sonnet/medium) | design-frame, frame, r6 x4, v3.2 s3-4, deep-dive 6.5/8.3/14.4/14.8 | proposal-P1-ecs.md | 10 headings, arithmetic, <=170 lines | done (no fix round) |
| design-P2 | same | same | proposal-P2-eks.md | same | done (no fix round) |
| design-P3 | same | same | proposal-P3-middle.md | same | done (no fix round) |
| d1-write | researcher:arch-writer (sonnet/medium) | rulings, frame, design-frame, P1-P3, r6 facts, v3.2 | C/library/research/r6/decision-v3.3.md s1-9 | R1-R12, R14, R15; numbers marked | done |
| d2-write | researcher:arch-writer (sonnet/medium) | d1 output, ticket-impact, renumber, epic, arch, repo (ro) | same file s10-11 | change list, code table, R13 | done |
| d3-check | researcher:skeptic (sonnet/high) | output + inputs | skeptic-v3.3.md | findings with id, severity, fix | done (10 BLOCKING, 17 MINOR, 1 ruling in doubt) |
| d4-fix | researcher:arch-writer (sonnet/medium) | skeptic, output | decision file + Resolution table | no BLOCKING open | done (BLOCKING presence checked by coordinator grep) |
