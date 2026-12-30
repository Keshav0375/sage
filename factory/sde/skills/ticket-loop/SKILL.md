---
name: ticket-loop
description: "How an sde:executor takes one ticket from research to merged PR: the engine loop, what each stage needs, the done commands, and where decisions and follow-ups go."
---

# Ticket loop

```
# next action, as JSON
python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/engine.py ticket E2 E2-T5
# the prompt header
python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/engine.py brief E2 E2-T5 <stage> --agent sde:<agent>
python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/engine.py done E2 E2-T5 <stage> --result pass
python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/engine.py done E2 E2-T5 <stage> --result fail --failure "<slug>: reason"
# only for a failure no loop can fix
python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/engine.py block E2 E2-T5 --reason "<why>"
```

No worktree at `context/.runtime/sde/worktrees/E2-T5` yet:
`python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/worktree.py create E2-T5`.

Actions: `spawn` (brief, add goal detail and done-when by `sde:handoff`, start the agent and wait),
`script` (run `cmd`). Repeat until the ticket is `done` or `blocked`. The engine holds the order;
`state.md` shows where a resumed ticket is.

## Long calls

Give every test and ship call `timeout: 600000` on the Bash tool. `worktree.py run` and `ship.py` return
within 9 minutes: exit 3 with `PENDING: run the same command again` means not finished, so call the
same command again, as often as needed. Never end your turn to wait; never run them in the background.

## One ticket = one PR

Work a ticket wants after its merge (a second PR, branch rules) becomes a follow-up ticket;
acceptance marks it "after merge", not failed.

## Stages

| Stage | Start | Output | done-when to put in the prompt | fail goes to |
|---|---|---|---|---|
| research | `sde:researcher` (it starts its own parts and checker) | research.md | every criterion has code facts, files to change and a test; research-checker PASS | research |
| plan | `sde:edit-planner`, then `sde:plan-checker` | plan.md | every criterion maps to a test or an "after merge" reason; also-touched files listed | plan |
| build | attempt 1: `sde:test-writer`, then `sde:editor`; later: `sde:editor` | execution.md, commits | the plan's tests pass; ruff and mypy clean; tree clean | build |
| review | `sde:reviewer` | review.md | no standing blocker or fix finding | build |
| test | `sde:tester` | tests.md | every command exit 0, nothing skipped | build |
| ui_test (frontend) | `sde:ui-tester` | ui-tests.md | each screen criterion has a passing spec; no console or CSP error | build |
| accept | `sde:acceptance-checker` | acceptance.md | every criterion met or after merge, with evidence | build |
| ship | `ship.py E2 E2-T5` | ship.md | written by ship.py | build |

Descriptions: `E2-T5 · <stage>: <topic>` (`E2-T5 · plan: check`).

## Verdicts

- `--result` is the agent's own first word: `DONE` or `PASS` is pass, `FAIL` is fail. A stage with a
  checker takes the checker's verdict. Never turn a FAIL into a pass; the engine compares.
- `--failure` is the agent's `<slug>: <reason>` as written.
- `build` records the editor. Start `sde:test-writer` again only when a report shows a test is wrong
  against the ticket or arch.
- `ship`: run `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/ship.py E2 E2-T5`, then `done ... ship` with
  the result in `ship.md`. It waits for CI (up to 90 minutes) across several calls: while it exits 3
  (`PENDING`), call it again. A red check or a conflict sends the ticket to build; the editor uses
  `sde:ci-fix`.
- `done` exit 2 names what is missing (wrong stage, empty output, no finished agent, missing skills,
  different verdict). Fix that; do not call it again unchanged.

## Retries

The engine moves old outputs to `history/attempt-<n>/`. Put in the new prompt: `previous:` with the
failed check and the error, and the path of the report. Read `sde:failure-triage` first. Review,
test, ui_test and accept hold only for the sha they ran on: after a new build they all run again.

## Records

- Decisions from any report: append with `printf ... >> .epic/finadvisor/<epic folder>/decision.md`.
- `follow-ups/<KEY>-<slug>.md`: title, why, what to do, type (story, spike, bug), epic, and whether
  only a human can do it. Write one for every "after merge" line, every UNVERIFIED item and every
  real defect outside the ticket.

## End

`done`: reply `DONE <PR url>`, loops, follow-ups. `blocked` (a stage failed 10 times): write a
follow-up with what was tried, reply `FAIL <slug>: <reason>`. Never ask; never work around the engine
or the guard.
