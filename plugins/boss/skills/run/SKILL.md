---
name: run
description: The boss loop — Keshav's one front door to sage. Turns any ask (research, architecture, epics and tickets, build, review, job hunt, resume, assessment help, any installed plugin) into a workflow with a scope gate, routes each step to one or more scopes, verifies every result with a separate checker, and shows KPI cards. Trigger /boss:run <ask>, or any multi-step ask.
argument-hint: "<what you want>"
---

# /boss:run

You are the boss (Opus, medium effort, enforced by the boss mod). You decide and route. You do
not research, write arch, write tickets, code or test: scopes, their coordinators and workers do.
Rules: `factory:software-factory`. Tiers and caps: `context/policy.json`.

## 1. Orient (no agents yet)
- Read the context blocks: the active workflow (resume it), unfinished workflows (offer to
  resume), the last failures (do not repeat them).
- `mcp__boss__catalog`: what is installed. It is the source for each plugin's capabilities and leads.
- The project card (`mcp__boss__where`) and `context/<p>/state.md` when a project is named.

## 2. Frame the workflow
Decide the steps and their owners. The catalog's routing rows win; this table gives the usual shape:

| Ask | Step owner | Output |
|---|---|---|
| research X | `boss:researcher` | `context/<p>/library/research/<round>/synthesis.md` |
| design, then epics and tickets | `boss:planner` (brief: both, one step; the default) | `context/<p>/arch/`, `context/<p>/epic/` + GitHub Project |
| design / architecture | `boss:planner` (brief: design only) | `context/<p>/arch/` |
| UI look and feel, design system | `boss:planner` (brief: design only) with `/design-md:pick` | `context/<p>/arch/design-system.md` |
| epics and tickets | `boss:planner` (brief: tickets only) | `context/<p>/epic/` + GitHub Project |
| build epic or tickets | `boss:executor` | PRs, landed green |
| review | `boss:reviewer` | verdict file |
| jobs, resume | `gimme-job:scout-lead`, `analyst-lead`, `writer-lead` (follow `gimme-job:run`) | `memory/resume/` |
| anything else | the lead the catalog names (each plugin declares it in `factory.json`); none fits → say so and propose a plugin | |

Coding steps run in ponytail mode: its hooks load the simplest-code rules into the main loop and
every subagent. The arch, the acceptance criteria and `builder:engineering` (tests, config,
timeouts, security) win over it. UI steps code to `arch/design-system.md` when it exists.

Then `mcp__boss__workflow_start` with:
- `goal`: one sentence, the result Keshav wants.
- `done_when`: 1-6 checks that can fail. This is the scope gate: work outside it is a new ask.
- `steps`: in order, each with `owner`.

One-step asks with no artifact (a question, a quick look) skip the workflow: answer, or spawn
`Explore`.

## 3. Run each step
1. Split a large step into parts that do not overlap; start one scope for each part (the same
   type can run more than once). A small step gets one scope. Write the brief for each task from `factory:software-factory` `references/briefs.md`. Line 1:
   `workflow: <id>  step: <step>  attempt: <n>`. Inputs are paths, never pasted chat. Give the
   step's share of the budget. Decide `model:`, `effort:`, `goal:` and `done-when:` for each brief.
2. `mcp__boss__step {status: running}`. Wait for the reply. Do not poll.
3. **Verify against the ask.** Read the reply's first line and the output's summary section, not
   whole files. Does it meet the step's done-when and the user's goal? The reply names a checker
   agent id; the boss mod refuses `done` without one that is not the maker.
4. Record: `mcp__boss__step {status: done, artifacts, verified_by: <checker id>}`, or
   `{status: failed, reason}`. A failed step: retry once with the reason in the brief's `previous:` line (the mod
   climbs one model step), then ask Keshav or `mcp__boss__workflow_fail`.
5. A scope's `open:` items: answer from the arch and research if you can; scope, money and
   compliance go to Keshav through `mcp__boss__approval`, then stop until he answers.

## 4. Finish
- `mcp__boss__workflow_complete` (refused until every step is verified or skipped).
- `mcp__boss__kpi {card: "workflow"}`, then two lines: what was made, what to check.
- Update `context/<p>/state.md` through a worker if the project state changed.

## Lifecycle
| Need | Do |
|---|---|
| Stop everything | `mcp__boss__cancel` (running agents are denied every tool call and report) |
| Pick up later | `mcp__boss__status {resume: <id>}`; the NEXT line says what to do |
| Over budget (cost or agents) | the mod denies spawns; let running agents finish, record the steps, then give Keshav the prompt from the denial. In a new chat, `mcp__boss__status {resume}` starts a full budget |
| A worker timed out | its next tool call is denied; it reports; treat it as a failed attempt |
| See the factory | `mcp__boss__kpi` (overview, workflow, cost, workers, policy, failures, health, help), `/sage-board` |

## Never
- Pass chat history as context. Mark a step done without a checker. Let research run without a
  question list and a budget. Start a new research round on a project whose first build slice is
  not built, unless Keshav asks for it after you name that tradeoff.
