---
name: execution-plan
description: "How the SDE planner orders one FinAdvisor epic: dependencies, spikes first, tickets that may not run together, and the execution.md the engine validates."
---

# Execution plan

The engine starts a ticket as soon as its `depends_on` are done and no `not_together_with` ticket is
running, up to 10 at once, taking `order` first. So you set three things: edges, exclusions, order.

## Inputs

`epico.md` (area, risk, extra dependencies, conflicts, spikes), `facts.json`, each ticket's
frontmatter. `context/finadvisor/epic/plan.md` sections 1, 4 and 7 give lanes, the dependency graph
and the conditional work.

## Edges (`depends_on`)

- Every key of the ticket file, done ones too, plus epico's `extra_depends_on`. Never fewer.
  A key of another epic stays in the list: the engine holds the ticket until that file says done.
- Add your own only for a named thing one ticket creates and the other uses (a module, a compose
  service, a config key, a CI file). Write it under `## Decisions`.
- A spike goes before every ticket its result can change, even where the file names no edge.

## Exclusions (`not_together_with`), symmetric

| Both tickets change | Why |
|---|---|
| `backend/migrations/versions/` | two new revisions give two Alembic heads |
| the same workflow file, or one splits CI while the other adds a job | the job list is pinned in `tests/ci` |
| `docker-compose.yml` services or `x-backend-env` | merge conflicts, and `check_compose.sh` |
| the same new module (`llm_gateway`, `chat_pipeline`, a Kong plugin) | both write its first shape |
| `backend/pyproject.toml` dependencies | `poetry.lock` cannot be merged by hand |

A shared one-line edit (`.env.example`, a count in `test_service_gate.py`, `docs/`) is no reason:
ship.py merges master first and the executor fixes a conflict. Every exclusion costs hours; name the
file in `## Not together`.

## Order

1. Spikes, the one that blocks the most first.
2. Then the ticket with the longest chain of tickets after it (critical path).
3. Among equals: tickets that create shared things (CI, compose, types) before their users; high
   risk before low, so a re-plan comes early.

## Integration slots

Only 2 integration test runs at once. More than about 6 tickets in one wave mostly wait; that is
fine, do not add edges for it.

## Example: E2 (from the ticket files of 2026-12-28)

| Wave | Tickets |
|---|---|
| 1 | E2-T1 (spike), E2-T3 |
| 2 | E2-T2 (spike, needs T1), E2-T4 and E2-T10 (need T3; both touch CI: not together) |
| 3 to 5 | E2-T5, then E2-T6, then E2-T7 |
| 6 to 8 | E2-T8 and E2-T15, then E2-T9, then E2-T11 |
| 9 to 11 | E2-T12, T13, T14, then E2-T16, then E2-T17 |

Read the files again: keys and edges may have changed. Waves explain the plan; the engine does not
wait for a whole wave.

## The json block

```json
{"order": ["E2-T1", "E2-T3", "E2-T2"],
 "tickets": {"E2-T1": {"depends_on": [], "not_together_with": []},
             "E2-T3": {"depends_on": [], "not_together_with": []},
             "E2-T2": {"depends_on": ["E2-T1"], "not_together_with": []}}}
```

Only open tickets, each exactly once in both places, no cycle, one fenced block in the file.

## Re-plan after a spike

Read the spike note (`docs/spikes/<id>.md` on origin/master) and its fallback. Running and done tickets
stay as they are. Change edges or exclusions of tickets not started, and add to
`.epic/finadvisor/<epic folder>/decision.md` what
each of them must now build.
