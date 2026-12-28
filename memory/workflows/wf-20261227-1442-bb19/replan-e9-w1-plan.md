# replan-e9 W1 steps (rules: replan-e9-plan.md)
| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| 1 write | researcher:ticket-writer af604e75c90aa4ce0 | replan-e9-plan.md | E9-T1..T3 files, moves-map-w1.tsv | plan rules met | done |
| 2 check | researcher:skeptic a48c6e28ca72eb8ac | rows, old text, files | verdict in reply | no lost row or requirement | done (3 findings groups) |
| 3 fix | af604e75c90aa4ce0 | checker report | same files | findings fixed | running |
