# E7 four-pair content split (coordinator, step tickets)
| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| w1 pairs 1,2 | researcher:ticket-writer sonnet medium | split-a-plan.md | E7-T6, T7, T10, T11 | plan applied, links ok, criterion table | running |
| w2 pairs 3,4 | researcher:ticket-writer sonnet medium | split-a-plan.md | E7-T13, T14, T21, T22 | plan applied, links ok, criterion table | running |
| check | coordinator (mechanical) | before-split copies, 8 files | criterion table | each old criterion in exactly one part, no stub text | todo |
