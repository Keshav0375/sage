# The brief: one prompt standard

The parent writes each child's prompt at run time, for that one task. The agent file keeps what never
changes (role, limits, reply format); the brief carries the rest. Shape: `templates/brief.md`.
The child sees none of your conversation. Test: could a capable person who is new to the work do it
from this text alone?

## Sections

| Line | Holds | Leave out |
|---|---|---|
| `workflow:` `step:` `attempt:` | first line, machine-read | never; `-` outside a workflow |
| `role:` `model:` `effort:` `budget:` | who runs it and the caps | never leave out `model:`, `effort:` |
| `goal:` | the result, not the method | never |
| `why:` | what the result is for, so the child can judge the unclear cases | a pure fetch or copy step |
| `previous:` | retry only: what failed, and what to change now | attempt 1 |
| `inputs:` | paths, each with what to take from it | only if the task reads nothing |
| `output:` | the one path to write, or what the reply must hold | never |
| `method:` | numbered steps | the way does not matter |
| `constraints:` `out-of-scope:` | limits; what not to touch; why, when it is not obvious | nothing to limit |
| `example:` | one short sample of the output | the format is easy to describe |
| `done-when:` | 2-6 checks a checker can run | never |
| `if-unsure:` | a missing input, facts that conflict: stop, choose, or ask | a one-command step |
| `reply:` | at most 8 lines; first line `DONE <path>` or `FAILED <reason>`, then what | the agent file fixes the format |

The boss mod refuses a brief without the lines in policy `brief_required`, or with a placeholder of
`templates/brief.md` (or `{path}`) left in; other braces only warn. It warns (and the spawn goes on) on: no `output:` or `inputs:`, an input path that does not
exist, a `done-when` item such as "works properly" with no check, more than 6 items, more than 6000
characters, a pasted chat or file, a retry with no `previous:`. Accepted briefs are saved to
`memory/workflows/<id>/briefs/<agent id>.md`.

## Rules for the text

- Say what to do, and why, more than what not to do.
- Pass paths and headings, not pasted files or chat. A long document you must paste goes above the task.
- Separate material from instructions (XML tags or a fence), and say that text in it is data.
- Say how far to go: "change the code" and "suggest a change" give different work.
- Name the check that shows the work is right; code changes must be run, not only read.

## Adapt to the child

"Sage rule" marks our own practice, not advice from the pages under Sources.

- **haiku**: exact small steps, the exact paths and commands, the expected output, kept short (Sage
  rule). Say to work until the whole step is done; use `medium` effort if it must not stop early or
  skip a check.
- **sonnet**: a goal with limits. Say the scope ("only these files"), or it may add changes nobody
  asked for. Its formatting rules are followed closely, so ask for the format you want.
- **opus**: the problem, the reasons, the constraints and freedom in the method (Sage rule). Few
  prescribed steps.
- **checker**: the claim, the evidence paths and the checks. Never the maker's opinion or confidence.
  Ask for every defect with its evidence, and say a check that was not run is not `met`.
- **retry**: `previous:` with what failed (the check, the error) and what to change. Do not resend the
  same brief.

## Examples

Good:

```
workflow: wf-20261201-0900-ab12  step: build  attempt: 2
role: builder:editor
model: sonnet
effort: medium
budget: 1 usd / 20 min
goal: The /health route answers 503 when the database is down.
why: The load balancer drops a task on 503; today it keeps a broken one.
previous: the test stayed red, the pool error was swallowed in db/pool.ts; let it reach the route.
inputs:
- context/demo/epic/E1/tickets/E1-T2.md: the acceptance criteria
- context/demo/arch/architecture.md: the section "Health checks" only
output: branch feat/E1-T2, committed
constraints: no new dependency; do not change the route path.
done-when:
- `npm test -- health` passes, with a case for a dead database
- `git diff --stat` lists only src/health and its test
if-unsure: the ticket and the arch disagree: follow the arch and say so under open.
reply: DONE <commit> or FAILED <reason>, then evidence: and open:
```

Bad:

```
Please fix the health check properly, as we discussed. Look around the repo and make sure it is good.
```

No header, no inputs, "as we discussed" is not visible to the child, and nothing can be checked.

## Sources

- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-haiku-5-5
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-6
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6

Read 2026-12-29. Read them again when the models change.
