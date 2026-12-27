# replan-e7 plan (attempt 1)
| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| w1 | ticket-writer sonnet/medium | T4, T5, E2-T2 line 61, T23 title, epic.md | moves-e7b-w1.md | brief done-when | running |
| w2 | ticket-writer sonnet/medium | T12, T13 | moves-e7b-w2.md | brief done-when | running |
| w3 | ticket-writer sonnet/medium | T18, T20, T21 | moves-e7b-w3.md | brief done-when | running |
| chk | coordinator (read/grep) | changed files | - | rules checked | todo |
| merge | coordinator | w1-w3 moves | moves-e7b.md | all rows | todo |
