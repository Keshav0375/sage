---
name: epic-analysis
description: "The questions epico answers about a FinAdvisor epic before any build, and how to get evidence for each: ready, done, unclear, stale, dependencies, conflicts, spikes, risk, areas, keys, done proof."
---

# Epic analysis

Your answers steer the whole factory: the planner orders by them, researchers start from them, the
acceptance checker uses your done proof. Every answer names its evidence.

## The questions

| # | Question | How to answer | Where it goes |
|---|---|---|---|
| 1 | Is the epic ready to build? | `facts.json`: are the epics in its `depends_on` done and merged on master? | `epic_ready`, `reason` |
| 2 | Which tickets are done or half done? | ticket `status`, closed issue, merged PR; half done: open PR, branch `feat/<KEY>-*` or `spike/<KEY>-*`, or part of the files already on origin/master | `## Tickets`; say what is left |
| 3 | Which tickets are unclear? | a criterion no command or test can check; two readings; a `TBD` or `ASSUMPTION` the build depends on | `unclear` plus your decision in `.epic/finadvisor/<epic folder>/decision.md` |
| 4 | Which no longer match the code or the arch? | readers check named paths, symbols and versions on origin/master; old providers (Anthropic, Voyage, Ollama); old ticket numbers (`epic/ticket-renumber.md`); an ADR newer than the ticket | `## Stale`: what to build instead |
| 5 | Which dependencies are missing? | a ticket uses a file, symbol, service or config key that another ticket of this epic creates | `extra_depends_on` |
| 6 | Which would edit the same files? | each ticket's file list against the shared files of sde:finadvisor-map; two Alembic migrations; same workflow or compose service | `not_together_with` |
| 7 | Which spikes change later tickets? | spike tickets and `epic/plan.md` section 7 "Conditional work": the result and its fallback | `## Spikes`: spike, tickets, what may change |
| 8 | What is risky? | high: RLS, roles or migrations; auth; money (budget, ledger); the SSE contract or a frozen interface; CI gates and branch rules; Terraform | `risk` |
| 9 | Which areas? | from the files: backend, database, ai, ingest, frontend, infra, observability (more than one is normal). `frontend` adds the Playwright stage | `area` |
| 10 | Which keys or accounts are missing? | OpenAI, AWS, Cognito, Langfuse, a GitHub setting, human labelling; name the stand-in (stub, cassette, `.env.integration` value, moto) | `demo_inputs`, `## Missing keys` |
| 11 | What proves the epic is done? | the epic's own acceptance lines and the last tickets' tests, as commands on master | `done_proof` |

## Judgement

- Ready is the default. `epic_ready: false` only when nothing can be built well: an earlier epic is
  not on master, or the tickets contradict the arch as a whole.
- One unclear ticket does not stop the epic: decide the conservative reading and record it.
- A ticket that only a human or a paid account can finish (human labels, a production run) stays in,
  with `demo_inputs`; what cannot be proved goes to the rundown.
- `extra_depends_on` and `not_together_with` cost speed. Add them for a named file or symbol, not
  for a feeling. `not_together_with` is symmetric: write it on both tickets.
- Never drop a dependency a ticket file already has.

## Checks before DONE

- Every open ticket has an entry in the json block; no done ticket has one.
- Each entry of `not_together_with` and `extra_depends_on` is a key of this epic with a named file
  in `## Same-file conflicts` or `## Missing dependencies`.
- No cycle in ticket dependencies plus yours.
- Each `done_proof` line is a command or a file, not a wish.
- The json block parses (no comments, no trailing commas) and is the only fenced block.
