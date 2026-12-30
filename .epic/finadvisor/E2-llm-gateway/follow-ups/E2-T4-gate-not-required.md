# The coverage gate does not block a merge yet

- type: story, epic: E2, human only: yes (branch protection; same step as E2-T3-run-branch-rules.md)
- Why: `backend-gate` is not a required check. PR #537 merged at 13:02:11Z, before `backend-coverage` ran its gate step (13:02:32Z). It passed, but a failure would not have stopped the merge. The next backend PRs can merge the same way.
- What: the owner runs `.github/scripts/branch_rules.py` as in `E2-T3-run-branch-rules.md`. Until then, check that `backend-gate` is green on each backend PR, also after the merge.
