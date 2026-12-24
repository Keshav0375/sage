# E1-T10 plan (coordinator)
R = context/.runtime/builder/finadvisor/E1-T10

| step | worker | output | state |
|---|---|---|---|
| A build | builder:editor | commit b173748, W/generations.md | done |
| B checks | runner, code-reviewer, security, warden | six reports on b173748 | done (findings) |
| C fix (the one round) | builder:editor mode=fix | commit d11ba52 | done |
| C re-check | four fresh checkers | six reports on d11ba52 | failed: tests RED (tests/compose/check_compose.sh:114 expects 0004), review-standards FAIL (OWNER_LOCK_TIMEOUT_MS not in Settings) |
| D rebase + last fixes (attempt 2) | builder:editor abad60df346d6dda4 | HEAD 9fa3233 | done |
| E re-check | runner a526a874969ef2d24, code-reviewer a3f1db9ed059937ef, security af224330611477eda, warden a280181bfe4ce37ae | six reports in R on 9fa3233: GREEN + 5 PASS | done |

## Verify turn (MAIN on 9fa3233, master 3dbbf08)
| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| F verify | builder:verifier | ticket, six reports, diff, rulings (1)(2) | R/verdict.md | GREEN/RED for 9fa3233 | running |
| G ship (GREEN only) | builder:brancher mode=ship | verdict.md | PR into master, W/turn-T10.md | PR open, MAIN detached | todo |
| H land | builder:runner | PR url | merged, #388 closed, card Closed, ticket done | MERGED | todo |
