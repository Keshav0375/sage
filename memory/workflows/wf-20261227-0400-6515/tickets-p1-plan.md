# tickets P1: small edits

| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| S1 edit | researcher:arch-writer (sonnet, medium) | ticket-split.md "Small edits", tickets, arch 08/14/15/16, backend/Dockerfile | W/small-edits.md + ticket edits | each item edited or "already right" with line | running |
| S2 check | researcher:skeptic (sonnet, low) | W/small-edits.md, tickets | verdict in reply | PASS per item with file:line; links.py 0 broken | todo |
