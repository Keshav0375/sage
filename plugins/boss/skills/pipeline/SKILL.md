---
name: pipeline
description: How work runs in sage — the boss (main loop) routes to scopes (boss:researcher, designer, planner, executor, reviewer) that start Sonnet coordinators, which brief cheap workers and checkers under context/policy.json; waves, briefs, file handoff and token rules. Load for any non-trivial task; the boss:run skill is the full loop.
---

# How work runs

The rules behind this file are portable: `factory:software-factory`. The loop is `boss:run`.

## Roles and tiers (enforced from `context/policy.json`)
| Depth | Role | Who | Model / effort | Does |
|---|---|---|---|---|
| 0 | boss | the main loop | Opus / medium | routes, briefs coordinators, verifies, records steps, asks Keshav |
| 1 | scope | boss:researcher, designer, planner, executor, reviewer; more than one can run, each on its own part | Opus | splits its part into tasks, briefs one coordinator per task, merges, returns finished work. No product writes, no shell. |
| 2 | coordinator | boss:coordinator (the gimme-job leads are coordinators on Opus at depth 1) | Sonnet | runs the lifecycle of one task: plan, brief, run, check, retry, return. No product writes, no shell. |
| 3 | worker | scouts, readers, writers, editor, runner, brancher, fetcher, gimme-job workers | Sonnet or Haiku | one task from one brief; output to a file; 8-line reply |
| 3 | checker | skeptic, code-reviewer, security-reviewer, warden, verifier, fact-checker, blind-judge | Sonnet | verifies one output with evidence; never fixes it |
| 4 | leaf | researcher:page-reader (under a scout) | Haiku | reads one source, quotes |

The boss mod applies model and effort on every model request, caps concurrent children, depth,
time, retries and cost, and denies tools and write paths outside the role. The parent decides
`model:`, `effort:`, `goal:` and `done-when:` in each brief at run time; the mod refuses a brief without
them (`brief_required`) and holds the model to the agent's `max_model`. The depth limit is 5; the
roles use 4. Mechanical work runs on Haiku only where a checker
checks it; nothing that decides, declares or verifies runs on Haiku.

## The five steps, each with a different owner
1. **Research**: workers gather evidence; a skeptic checks it.
2. **Decide**: a scope (or the boss), from two proposals when there is a real tradeoff,
   after a skeptic attacks the leader. Each decision is an ADR. Only goals, scope, compliance and
   money go to Keshav.
3. **Do**: a worker produces the change.
4. **Verify**: checkers that did not do the work check it.
5. **Declare**: `mcp__boss__step` with `verified_by` = the checker's agent id. The mod refuses a
   maker as its own verifier. Nobody declares from their own work.

## The brief (every spawn)
Use `factory:software-factory` `templates/brief.md`. The first line is machine-read:
`workflow: <id>  step: <step>  attempt: <n>`. Then role, budget, goal, inputs (paths), output
(one path), done-when, out-of-scope, reply format. Subagents do not see this conversation.

## Waves: parallel only when inputs are independent
- Write the step's dependency graph in one line (`A, B → C → D, E`) before spawning.
- At most `max_concurrent` children per parent (see the policy); the mod denies more.
- One agent with a clear list beats many agents with one item each when inputs are shared.
- Loop until the checker passes, at most `retry.max_attempts`; attempt 2 runs one model step up.
  Then the step fails with a reason, which goes to `memory/failures.jsonl`.

## Token rules
1. **Files, not replies.** Every agent writes its output to a file and replies `DONE <path>` or
   `FAILED <reason>` plus at most 7 lines. Pass paths, never pasted reports.
2. **Slices, not whole documents.** Give the exact sections (`deep-dive/05-data-model.md#tables`).
   Read by heading (Grep `^## `, then Read with offset/limit). Deep-dive files stay under 250 lines.
3. **Resume, do not respawn.** A follow-up goes by SendMessage to the agent that holds the context.
4. **State in files.** Progress lives in `context/<p>/` and in `memory/workflows/<id>/workflow.json`.
   The mod puts the resume block in every prompt and keeps it through compaction.
5. **Write by section, write early.** Create or replace a whole section in one write; write the
   output file in the first turns, so a stop loses nothing.
6. **Budget guard.** When the `budget-guard` weekly line is present, start no new work or agents;
   finish running work and save. Cost and agents per workflow are capped for each chat. At the
   cap, give Keshav the prompt from the denial; a new chat resumes the workflow with a full budget.
7. **Measure.** `mcp__boss__kpi` shows cost, workers, denials and failures; `/sage-board` shows all.

## The pipelines
- **Product**: research (boss:researcher) → design (boss:designer) → plan (boss:planner, GitHub
  Project with design links) → build (boss:executor, builder workers) → review (boss:reviewer).
- **Jobs**: gimme-job leads (scout, analyst, writer) with their workers and the blind judge.
