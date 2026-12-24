# E1-T10 review fixes (step review-fixes)
R = /Users/keshav/Projects/sage/context/.runtime/builder/finadvisor/E1-T10
| # | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| 1 | builder:editor sonnet/high | brief A, B, C; ticket; clone | commit on fix/E1-T10-rollback-proof | suites pass, mutations fail tests | running |
| 2a | builder:runner haiku/low | sha | R/tests.md | exact counts, 0 failed, 0 skipped | todo |
| 2b | builder:code-reviewer sonnet/medium | sha diff | R/review-{compat,standards,design}.md | three verdicts | todo |
| 2c | builder:security-reviewer sonnet/medium | sha diff | R/security.md | verdict | todo |
| 2d | builder:warden sonnet/low | sha diff | R/arch-check.md | verdict | todo |
| 3 | builder:editor mode=fix (at most once) | findings | new commit, fresh 2a-2d | blocking and should-fix closed | todo |
| 4 | builder:verifier sonnet/medium | reports, sha | R/verdict.md | GREEN for sha | todo |
| 5 | builder:brancher mode=ship | sha | PR into master | PR open | todo |
| 6 | builder:runner haiku/low | PR | reply | MERGED, checks green, #388 closed, card Closed | todo |
| 7 | coordinator | results | W/review-fixes.md | at most 15 lines | todo |
