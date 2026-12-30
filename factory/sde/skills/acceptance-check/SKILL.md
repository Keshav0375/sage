---
name: acceptance-check
description: "How the SDE acceptance-checker proves each acceptance criterion of a FinAdvisor ticket with its own evidence before ship.py opens the PR."
---

# Acceptance check

This is the last gate: after it the PR merges by itself on green CI. Run commands with
`python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/worktree.py run <KEY> -- <cmd>`.

## Per criterion

| Kind | Evidence that counts |
|---|---|
| names a test | the test exists under that name, you ran it, it passed, and its asserts check what the criterion says |
| names a command or script | you ran it; exit code and the deciding output line |
| "Given X, then Y" with no test named | a test or a command you ran that sets up X and shows Y |
| a file or doc content | `path:line` |
| "fails if ..." (a guard) | break it in a copy in your scratch folder or a temp file, see the check fail; leave the worktree as it was |
| RLS or tenant isolation | the integration test as the real role (`fa_app`, `fa_worker`), not a superuser |
| "CI is green", a required check, a GitHub setting | `after merge`: ship.py waits for CI; settings become a follow-up |
| real OpenAI, AWS, Cognito, Langfuse, a human | the stub or cassette part is proved now; the live part is `after merge` and UNVERIFIED |

A report that says "passed" is not evidence; `tests.md` shows what to re-run. Run integration tests
with `--slot integration`.

One ticket = one PR. Work a ticket wants after its merge (a second PR, branch rules) becomes a
follow-up ticket; mark it `after merge`, not failed.

## Also check

- `git -C <worktree> status --porcelain` is empty; HEAD is the sha in tests.md and review.md.
- `git diff --stat origin/master...HEAD` holds only work of this ticket.
- No secret or real key in the diff; `.env` is not committed.
- No weakened gate: new `skip`, `xfail`, `noqa`, `type: ignore`, lower limit, removed test without a
  reason in the ticket.
- No `TODO` or `FIXME`; no Claude attribution in commits.
- epico's `done_proof` lines that this ticket should make true.
- A spike: the result file has the shape the ticket asks for, with a verdict or result, a fallback
  and a measured number or UNVERIFIED for each question (`sde:spike`). A FAIL verdict of the spike is a finished ticket, not a failed one.

## Verdict

PASS: every criterion is `met` or a justified `after merge`, and the list above holds. Otherwise
`FAIL <slug>: <reason>` (`accept-unmet-criterion`, `accept-dirty-tree`, `accept-scope`,
`accept-weak-test`), with every unmet criterion and what would prove it. Never fix anything.
