# Part B plan (step arch-text), attempt 1

Outputs are in-place edits under context/finadvisor/arch/deep-dive/. Table of 10 edge jobs lives in 08 section 8.3.

| Step | Worker | Inputs | Output | Done-when | State |
|---|---|---|---|---|---|
| W1 | arch-writer sonnet/medium | rules.md, decision s1-5, 10a rows 04, 04-1, 05, 06 | 04, 04-1, 05, 06 | 10a rows applied, no leftovers | running |
| W2 | arch-writer sonnet/medium | rules.md, decision s1-4, 6, 9, 12, 10a rows 02, 07, 09 | 02, 07, 09, history/07 | 10a rows applied, <=250 lines | running |
| W3 | arch-writer sonnet/medium | rules.md, decision s2-4, 7, 8, 10a rows 01, 03, 08, 12, 13 | 01, 03, 08, 12, 13, history/12 | 10a rows applied, <=250 lines | running |
| C | skeptic sonnet/medium (fresh) | all Part B, decision, Acceptance | findings in reply | every Acceptance line judged with file:line | todo |
| F | the owning writer (one round), then C re-check | skeptic findings | same files | fixed lines confirmed | todo |
