---
name: review-code
description: How to review any FinAdvisor ticket diff for correctness, ticket coverage and repo conventions, with evidence.
---

# Review: code

Every ticket gets this review; area reviews add `sde:review-security`, `sde:review-database`,
`sde:review-ai`, `sde:review-frontend`, `sde:review-infra`. Do not edit code.

## Inputs

`git diff origin/master...HEAD` in the worktree, the ticket file, `plan.md`, the arch sections
in `arch_refs`. Do not take the editor's summary as evidence.

## Checks

| Check | How | Evidence |
|---|---|---|
| Each acceptance criterion is met | find the code and the test for it | criterion -> `path:line` and test id, or "unmet" |
| Named tests exist and can fail | grep each test name; read its asserts | a test that passes with the feature removed |
| Logic on failure paths | walk timeout, error, empty, duplicate, concurrent for each new branch | input -> wrong outcome |
| Callers still work | `git grep -n` each changed signature, setting and event | the unchanged caller that breaks |
| Arch match | names, keys, codes, defaults vs the cited section | arch sentence vs code line |
| Scope | every changed file serves the ticket or its plan | the unrelated hunk |
| Nothing lost | deleted code, tests and validation have a reason in the ticket | the removed guard |
| No weakened gate | skips, `xfail`, lower limits, `# type: ignore`, `noqa`, allowlist entries | the line and what it hides |
| Area rules | the code skill of each touched area (`sde:code-backend` and its siblings) | rule and `path:line` |
| Docs | a changed command, key or path is updated in `docs/`, `.env.example` | the stale line |
| Leftovers | debug prints, commented code, TODO or FIXME, committed `.env` | `path:line` |

Run a check yourself when doubt remains: a small failing test in a temp folder is the best
evidence. Never a paid or live call.

## Finding format

`severity path:line` - what breaks, for whom, with which input - source rule - smallest fix.

- blocker: wrong result, data loss or leak, security hole, unmet criterion.
- fix: missing test of a new branch, arch mismatch, broken convention that CI or a later ticket
  will hit.
- note: everything else; it does not fail the ticket.

FAIL when there is any blocker or fix. First reply line `PASS` or `FAIL <slug>: <reason>`.
Report all findings at once, so one fix round can close them. On a repeat review, check the old
findings first, then only the new diff; do not raise new notes on unchanged lines as failures.

## Not a finding

- A style choice that ruff, the formatter and mypy accept.
- A different design that is also correct, or a change the ticket did not ask for.
- Old code the diff did not touch and did not make worse (note it once as a follow-up).
- Something the ticket or arch puts out of scope, or gives to a named later ticket.
- An ASSUMPTION the arch or ticket states, when the code follows it.
- A guess without a path, an input or a source.
