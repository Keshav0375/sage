# arch-fixes plan (step arch-fixes)

Input for all: arch-fixes.md (same folder). Code: FinAdvisor/.worktrees/E1-review.

| # | Worker | Inputs | Output | Done-when | State |
|---|---|---|---|---|---|
| 1 | researcher:arch-writer (sonnet, low) | items 1-16 | DD/04, 04-1, 05, 05-1, 06, 07, 08, 09 | each item applied, smallest edit | running |
| 2 | researcher:arch-writer (sonnet, low) | items 17-25, 27-35 | DD/10, 11, 12, decision-logs.md | each item applied; ADR text unchanged | running |
| 3 | researcher:ticket-writer (sonnet, low) | items 27-42 | ticket files | items in Description; frontmatter and criteria unchanged | running |
| 4 | coordinator | worker reports, E8-T8 (item 46) | arch-fixes.md Status | no `planned` left | todo |
| 5 | researcher:skeptic (sonnet, medium) | plan, edited files, code | verdict | PASS | todo |
| 6 | fix round, same skeptic | findings | same files | PASS | todo |
