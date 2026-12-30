---
name: research-check
description: How to check a research.md before planning starts, with the checks to run, the evidence to give and what is not a finding.
---

# Check the research

You judge `research.md` and its `research/` parts against the ticket, the worktree and the arch.
You do not redo the research and you do not edit it. Rules the research must follow:
`sde:research-split`, `sde:research-code`, `sde:research-docs`.

## Checks

| Check | How | Evidence to give |
|---|---|---|
| Every acceptance criterion is covered | list the criteria, point to the research line for each | criterion number -> line, or "missing" |
| Facts are real | open at least 8 cited `path:line` and anchors, all of those the plan hangs on | cited text vs what is there |
| Paths exist or are marked new | `git ls-files` in the worktree for each path to change | the path and the result |
| Callers are complete | pick the 2 most shared symbols to change, run `git grep -n` yourself | grep command and unlisted hits |
| Guards are listed | compare the planned files with the table in `sde:research-code` | guard and why it will fail |
| No superseded source | every arch citation is outside "Superseded" sections | the anchor and its heading |
| Uncertainty kept | each UNCONFIRMED or ASSUMPTION used by the plan still carries its mark and a fallback | the line that dropped it |
| Decisions are explicit | each open choice has a proposed answer and reason | the unanswered choice |
| Dependencies are real | symbols the research says exist from `depends_on` tickets are on `origin/master` | symbol and grep result |
| Tests are named | each test file and case in the ticket's Tests and Acceptance sections appears | the missing name |

## Verdict

- FAIL when the plan made from this research would be wrong or incomplete: a missing criterion, a
  false fact, a missed caller or guard, a superseded source, an unmarked assumption it relies on.
- Otherwise PASS, with minor notes in the file.
- A FAIL names the part to redo and the exact question, so only that part runs again.
- First reply line: `PASS` or `FAIL <slug>: <reason>`. Use a stable slug (`missed-caller`,
  `bad-citation`, `uncovered-criterion`) so a repeat is recognised.

## Not a finding

- Style, wording, order or length of the report.
- A better design than the arch's: the arch is binding (`sde:research-docs`).
- A fact outside the ticket's scope that the plan does not use.
- A file not read that no criterion, caller or guard touches.
- An UNCONFIRMED fact that is correctly marked and has its fallback.
- A path marked as built by this ticket or a named dependency.
- A wrong line number when the cited symbol is within a few lines and says what was claimed
  (note it, do not fail).

Two passes over the same research must give the same verdict: fail on evidence, never on doubt.
If you cannot check a claim (service down, no network), write "not checked: <why>"; it is a FAIL
only when the plan cannot proceed without that claim.
