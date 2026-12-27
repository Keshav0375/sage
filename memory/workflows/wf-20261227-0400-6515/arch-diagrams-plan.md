# Plan: arch-diagrams (coordinator, attempt 1)
| # | Worker | Inputs | Output | Done-when | State |
|---|---|---|---|---|---|
| 1 text | researcher:arch-writer, sonnet/medium | decision 10a, rules.md, deep-dive | architecture.md, state.md, small fixes | 10a rows, fixes c, link check 0 broken | running |
| 2 diagrams | researcher:arch-writer, sonnet/medium | decision 10a, rules.md, deep-dive, render.py | architecture-diagram.md, diagrams/ | render.py exit 0, no user route to Kong | running |
| 3 check | researcher:skeptic, sonnet | outputs of 1 and 2 | verdict | brief done-when | todo |
