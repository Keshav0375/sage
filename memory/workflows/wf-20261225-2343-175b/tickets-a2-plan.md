# tickets step, attempt 2 (contract: tickets-e2-plan.md "Shared contract")
| Step | Worker | Inputs | Output | Done-when | State |
|---|---|---|---|---|---|
| A | researcher:ticket-writer a6f328410ddea0c0d | contract T4 + budget, decision 2/3/6/9 | E2-T4 file | section 6 row, links.py resolves | done |
| B | researcher:ticket-writer a2217f13bca1904c0 | contract T13, T14 | E2-T13, E2-T14 files | section 6 rows, links.py resolves | done |
| C | coordinator (read only) | T3, T4, T6, T13, T14 | - | no contradiction | done (no fix round; independent check is the boss's) |
