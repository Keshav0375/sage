# C2 plan (step tickets): E4, E5, E1-T8

| # | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| 1 | general-purpose (sonnet, medium) | rulings, frame, arch | E4-data-platform/** edited in place | rulings E4 applied; anchors resolve | running |
| 2 | general-purpose (sonnet, medium) | rulings, frame P1, arch, E2-T6 (read) | E5-evaluation-llmops/** and E1-T8 edited in place | rulings E5, P1, E1-T8 applied; anchors resolve | running |
| 3 | Plan (sonnet) checker | outputs of 1, 2 | verdict (reply) | brief done-when, all items | todo |
