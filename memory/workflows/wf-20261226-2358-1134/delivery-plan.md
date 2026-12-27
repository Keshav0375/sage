# delivery plan (research-plan-delivery.md), EV = context/finadvisor/library/research/r6/
| step | worker | input | output | done-when | state |
|---|---|---|---|---|---|
| A | docs-reader sonnet low | plan "Worker A" | EV/D1-edge.md | each item sourced or UNCONFIRMED | running |
| B | docs-reader sonnet low | plan "Worker B" | EV/D2-internal-gateway.md | same | running |
| C | docs-reader sonnet low | plan "Worker C" | EV/D3-images-rollback.md | same | running |
| D | general-purpose sonnet low | D1-D3 | EV/delivery-facts.md | <=220 lines, sections 0-7 | todo |
| S | skeptic sonnet high | delivery-facts.md | EV/D5-skeptic.md | 12-15 claims checked, 10 jobs present | todo |
