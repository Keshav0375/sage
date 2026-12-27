# platform facts: step plan (workflow wf-20261226-2358-1134, step research)

Cap 2.5 USD / 50 min, max 3 agents at once. r6 = context/finadvisor/library/research/r6/. wf = this folder.

| # | Worker | Model/effort | Inputs | Output | Done-when | State |
|---|---|---|---|---|---|---|
| P1 | researcher:docs-reader | sonnet/low | frame.md, r5b/A1A2 | r6/P1-prices-freeplan.md | price or answer + URL + date, or UNCONFIRMED | done |
| P2 | researcher:docs-reader | sonnet/low | frame.md | r6/P2-scaling-rollout.md | same | done |
| P3 | researcher:docs-reader | sonnet/low | frame.md | r6/P3-security.md | same | done |
| P4 | researcher:docs-reader | sonnet/low | frame.md, r5b/A3A4 | r6/P4-kong.md | same | done |
| M | coordinator | - | P1-P4 | wf/platform-facts.md (role cannot write context/; caller moves it to r6) | 5 sections, price table, estimate, UNCONFIRMED | done |
| P5 | researcher:skeptic aef6b892676cff675 | sonnet/medium | wf/platform-facts.md | r6/P5-skeptic.md | claims re-opened, VERDICT | checking (pass 2) |
| F | coordinator | - | P5 pass 2 | wf/platform-facts.md | corrections applied, "Checked by" line | todo |
