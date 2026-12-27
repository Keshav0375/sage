# replan E8 (step replan)
N = memory/workflows/wf-20261227-1442-bb19. T = context/finadvisor/epic/E8-observability.

| # | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| 1 | W1 ticket-writer sonnet | N/content-rules.md, N/ci-rules.md, T/tickets/E8-T1..T8, T/epic.md | edits + N/moves-e8-w1.md | rules 1-12; epic.md true for v3.4 | running |
| 2 | W2 ticket-writer sonnet | same rules, E8-T9..T17 | edits + N/moves-e8-w2.md | rules 1-12 | running |
| 3 | W3 ticket-writer sonnet | same rules, E8-T18..T25, E9-T7 | edits + N/moves-e8-w3.md | rules 1-12 + specials | running |
| 4 | coordinator read check | changed files vs content-rules | fixes by SendMessage | file-by-file read | todo |
| 5 | coordinator join | moves-e8-w*.md | N/moves-e8.md | all rows present | todo |

Independent check: run by the scope (brief).
