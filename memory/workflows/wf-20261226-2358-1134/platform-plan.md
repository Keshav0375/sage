# platform facts: step plan (workflow wf-20261226-2358-1134, step research)

Cap 2.5 USD / 50 min, max 3 agents at once. r6 = context/finadvisor/library/research/r6/

| # | Worker | Model/effort | Inputs | Output | Done-when | State |
|---|---|---|---|---|---|---|
| P1 | researcher:docs-reader | sonnet/low | frame.md, r5b/A1A2 | r6/P1-prices-freeplan.md | every item has price or answer + URL + date, or UNCONFIRMED | running |
| P2 | researcher:docs-reader | sonnet/low | frame.md | r6/P2-scaling-rollout.md | same | running |
| P3 | researcher:docs-reader | sonnet/low | frame.md | r6/P3-security.md | same | running |
| P4 | researcher:docs-reader | sonnet/low | frame.md, r5b/A3A4 | r6/P4-kong.md | same | todo |
| M | coordinator | - | P1-P4 | r6/platform-facts.md | 5 sections, price table, estimate, UNCONFIRMED list | todo |
| P5 | researcher:skeptic | sonnet/medium | platform-facts.md | r6/P5-skeptic.md | load-bearing claims re-opened, VERDICT | todo |
| F | coordinator | - | P5 | r6/platform-facts.md | corrections applied, "Checked by" line | todo |
