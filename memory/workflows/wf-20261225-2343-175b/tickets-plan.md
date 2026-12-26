# tickets step, part E3-E8 + plan (coordinator, attempt 1)
Budget $2.2. Inputs for all: ticket-rules.md, decision-v3.2.md sections 3, 4, 6, 9.

| step | worker | output (context/finadvisor/epic/) | done-when | state |
|---|---|---|---|---|
| W1 | ticket-writer, sonnet/medium | E3, E4, E6 tickets + epic.md; new E4-T12, E4-T13 | section 6 and 9 items in files | running |
| W2 | ticket-writer, sonnet/medium | E5, E8 tickets + epic.md; new E8-T9; README.md; plan.md prose | same; tables untouched | running |
| W3 | ticket-writer, sonnet/medium | E7 tickets + epic.md; new E7-T16..T22 | same; E7-T11 no prod dependency | running |
| L | one writer, after W1-W3 | links.py output | exact output returned | todo |
| C | coordinator | frontmatter checks | keys, size, depends_on = section 6 | todo |
