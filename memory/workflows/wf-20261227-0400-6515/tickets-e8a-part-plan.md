# Part plan: step tickets, E8-T1 to E8-T12
| # | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| W1 | researcher:ticket-writer (sonnet, medium) | tickets-e8-plan.md, arch 09/07/05 | E8-T1..T7 + tickets-e8-a-w1.md | brief done-when | running |
| W2 | researcher:ticket-writer (sonnet, medium) | tickets-e8-plan.md, arch 14/15/16/07/08/05.1 | E8-T8..T12 + tickets-e8-a-w2.md | brief done-when | running |
| C | coordinator reads T9..T12, one fix round max, merges tickets-e8-a.md | W1, W2 outputs | tickets-e8-a.md | 12 rows | todo |
No checker here: the caller runs one for all of E8.
