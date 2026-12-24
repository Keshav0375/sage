# epic-review part A: test counts at 9fa3233

| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| epic-review (A1 run) | builder:runner, sonnet, medium | worktree E1-review, env/E1-review.env | epic-review-A.md + logs | all items of coordinator step 5; containers gone; no tracked change | running |
| epic-review (A2 check) | checker, sonnet, low | epic-review-A.md, raw logs | verdict | totals agree with log tails and junit | todo |
