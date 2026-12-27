# Plan: step tickets, "apply the ticket map"

| # | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| 1 | general-purpose aa7c36697cda25b9d, sonnet, medium (one writer) | ticket-map.md, ticket-order.md, layout SKILL, decision-v3.3.md 10c, epic/, arch/, state.md | apply_ticket_map.py + edited files | check_plan.py all OK, links.py 0 broken, greps of J empty | done |
| 2 | coordinator (Read/Grep) | step 1 output | verdict | mentions, 11 stubs, 2 epic.md correct | done; final check by the caller |
