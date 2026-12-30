# Bring the new epic_flow.py to the default branch

- type: story, epic: E8 (before it closes), human only: no
- Why: `issues` events of `epic-flow.yml` run the copy of `.github/scripts/epic_flow.py` on `main`, the default branch. E2-T4 merges into `master`, so that copy keeps nine epics in `ORDER` and does not set `Ticket type`.
- What: merge `master` into `main` (or copy the script) before E8 closes, then check that E9 (#525) starts after E8.
- Source: E2-T4/research.md, Decision 12.
