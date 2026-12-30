---
name: rundown
description: "The end of an SDE run: what merged, what is blocked and why, what the user still has to do, demo values, decisions, cost and time. Load when engine next returns the rundown action."
---

# Rundown

The only time the user gets a report. Short, true, and every gap has a next step.

## Steps

1. `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/report.py E2 --write` writes `report.md` (in
   `memory/sde/<epic folder>/<run>/`) and the `rundown.md` skeleton (in
   `.epic/finadvisor/<epic folder>/`): merged tickets with PR links, blocked with why and tries,
   demo values, decisions, follow-ups, cost, time, loops.
2. Read every `follow-ups/*.md`, `decision.md`, and each blocked ticket's `state.md` and last report.
3. Complete `rundown.md`. Keep the script's numbers as they are.
4. Check two claims against the source before you write them: a merged ticket has its PR merged
   (`gh pr view <n> --repo Keshav0375/FinAdvisor --json state`), and `status E2` agrees on counts.
5. Record it: `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/engine.py done E2 - rundown --result pass`.

## rundown.md

```
# E2 rundown
Result: 14 of 17 merged, 2 blocked, 1 waiting. 9 h 12 min. 212 USD. 23 loops.

## Merged
| ticket | PR | loops | note |

## Not done
| ticket | state | why (the last failure, plain words) | what was tried | what it needs |

## So we need these tickets
| new ticket (title) | type: story, spike or bug | epic | why | from |

## Only you can do
<accounts, keys, human labelling, GitHub settings, paid runs: one line each, with the exact step>

## Demo values and unverified
<which key or service was faked, where, and what a real one must prove>

## Decisions taken
<the ones that change behaviour, cost or the arch>

## Arch notes to record in sage
<spike addenda, places where code and arch now differ>
```

## Rules

- A follow-up is work somebody must do. Each one has a title good enough to be a ticket. SDE writes
  no tickets and changes no arch: it lists them.
- "UNVERIFIED" stays on anything proved only with a stub, a cassette or a demo value: OpenAI, AWS,
  Cognito, Langfuse.
- A blocked ticket names the failing check, not "it failed".
- Missing cost data: write `cost not recorded`, never an estimate as a fact.

## The reply in chat

At most 12 lines: the result line, merged tickets in one line, each blocked or waiting ticket in one
line with its reason, the new tickets needed, what only the user can do, and the path of
`rundown.md`. No table of everything.
