# E7 part A plan (step replan)
| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| W1 | researcher:ticket-writer (sonnet, medium) | content-rules.md, ci-rules.md, E7-T1,T2,T3,T6,T7,T8,T9,T10 | N/moves-e7a-w1.md + tickets in place | Tests section, live criteria moved, rows | done |
| W2 | researcher:ticket-writer (sonnet, medium) | same rules, E7-T11,T14,T15,T16,T17,T19,T22,T23 | N/moves-e7a-w2.md + tickets in place | same | done |
| check | coordinator read each ticket file against content-rules.md | W1, W2 | fixes by SendMessage (E7-T3, E7-T14) | every file passes | done |
| join | coordinator | moves-e7a-w1/w2 | N/moves-e7a.md | all rows present | done |

Part B (T4,T5,T12,T13,T18,T20,T21, epic.md): waits for a later message. Not started.
