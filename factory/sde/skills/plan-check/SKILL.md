---
name: plan-check
description: "The checks the SDE plan-checker runs on the epic's execution.md and on a ticket's plan.md before any code is written."
---

# Plan check

Fail on evidence: a missing item, a false fact, a rule broken. Not on style or another valid design.

## execution.md (stage epic_plan)

| Check | How |
|---|---|
| json block parses, exactly one fence | `python3 -I -c` over the text between the fences |
| open tickets once each in `order` and `tickets` | compare with the ticket files whose status is not done |
| no cycle | topological sort of `depends_on` |
| no edge of a ticket file lost, no extra edge from epico lost | compare each ticket's `depends_on` with its file and `epico.md` |
| `not_together_with` symmetric and justified | both directions; the named file is in both tickets |
| spikes before what they change | each spike in `## Spikes` is an ancestor of those tickets |
| conflicts not missed | for each pair that can run together: both add an Alembic revision, or edit the same workflow, compose service or new module? |
| order | spikes first, then the longest chain |

## plan.md (stage plan)

| Check | How |
|---|---|
| every acceptance criterion has a test or an `after merge` reason that holds | line by line against the ticket |
| `after merge` is not used to dodge a testable criterion | could a test or command prove it now? |
| paths and symbols exist, or are marked new | Read and grep in the worktree |
| callers listed | grep the two most shared changed symbols yourself |
| the "change together" table of sde:edit-plan is applied | new key, test, job, folder, dependency, table |
| arch match | names, routes, keys, codes and defaults against the cited section |
| stale providers | no Anthropic, Voyage or Ollama added |
| rules of sde:finadvisor-map | RLS, config knobs, no text in logs, no transaction across a stream |
| scope | nothing the ticket does not ask for; its "Out of scope" respected |
| commands | the prove-it commands exist in the repo or are added by the plan |

## Report and verdict

Each check: `ok`, `fail` with file:line, or `not checked` with the reason. A check you did not run is
not `ok`. First reply line `PASS` or `FAIL <slug>: <reason>` with a stable slug:
`plan-missing-criterion`, `plan-missed-caller`, `plan-arch-mismatch`, `plan-cycle`,
`plan-lost-edge`, `plan-conflict-missed`. List every defect at once, so one retry can fix them.

## Not a finding

- Wording, order of sections, or a different but correct design.
- An edit order that differs from yours when tests can still pass.
- A wrong line number where the named symbol is right.
