# replan-e9 W2 (coordinator steps). Rules: replan-e9-plan.md

| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| 1 write | researcher:ticket-writer (sonnet, medium) | replan-e9-plan.md, its listed sources | E9-T4, T5, T6, epic.md, moves-map-w2.tsv | brief done-when | running |
| 2 check | researcher:skeptic (haiku, low) | rows, old text, files | findings in reply | every row and script step compared | todo |
| 3 fix | same writer, once | findings | same files | findings closed | todo |
