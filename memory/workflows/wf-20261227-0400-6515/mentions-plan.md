# Split mentions and erasure drill document (step: tickets)
| # | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| 1 | researcher:ticket-writer (sonnet, medium) | split-a-plan.md, split-mentions.md, split-map.md | epic/ (not E5, E8, not the eight pair files), state.md | rows for these files changed or confirmed; E7 epic.md lists T1..T24; E4-T10/E7-T24 agree | running |
| 2 | researcher:arch-writer (haiku, low) | decisions in brief | arch/ ticket keys | listed keys changed | running |
| 3 | general-purpose (haiku, low), after 1 and 2 | links.py, check_plan.py | none | 0 broken links; only allowed checks fail | todo |
