# Levels and turns (2026-12-24 14:35). Wins over rules.md and parallel.md where they differ.

- context/policy.json version 7: the scope (boss:executor) starts one boss:coordinator (Sonnet) for its ticket; the coordinator starts the builder workers and checkers (at most 4 at once). The scope does not start workers. No agent cap other than the policy: 200 agents and 120 usd per chat, 3 usd per agent.
- Every brief at every level has `model:`, `effort:`, `goal:` and `done-when:` lines. Builder briefs start with the workflow line, then `project: finadvisor` and `ticket: <key>`.
- Time limits from the first spawn: scope 180 min, coordinator 90, editor 45, runner 30, checker 20. A resume does not reset them. Use fresh agents.
- The six reports go to /Users/keshav/Projects/sage/context/.runtime/builder/finadvisor/<ticket>/ : tests.md, security.md, arch-check.md, review-compat.md, review-standards.md, review-design.md. Line 1 is `sha: <full HEAD sha>`, line 2 is the status.
- Three separate reviews are not necessary: one code-reviewer writes the three review files.
- Verify turn: only the boss gives it. When the six reports are fresh and pass, reply `READY <ticket> <full sha>` and stop. The boss puts the main clone on the branch and starts the verify and ship part. T7 and T10 must never touch the main clone before that.
- Before READY: rebase the unpushed branch on the newest origin/master, run the full unit and integration suite once on that commit, then the checkers.
- GitHub merges a PR by itself on green CI: open the PR only after GREEN.
