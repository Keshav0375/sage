# Pin the coverage gate settings with tests, and make epic_flow.py tolerate board gaps

- type: story, epic: E2, human only: no
- Why: the shipped gate is right, but later edits could weaken it with green tests. The code review part called the first two points FAIL; the reviewer lowered them to notes (E2-T4/review.md, notes 1, 2, 4, 5, 6).
- What, tests: assert `below 90%` in `test_uncovered_changed_lines_fail`; a case for a never-imported file in a folder without `__init__.py`; a `tests/ci` check that the workflow passes the base ref to `coverage_gate.sh`.
- What, `epic_flow.py`: skip items with the label `epic` that are not in `ORDER` yet (they would get Story); do not raise KeyError when an epic of `ORDER` is not on the board.
