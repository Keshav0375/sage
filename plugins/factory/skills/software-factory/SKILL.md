---
name: software-factory
description: Portable rules for building or auditing any agent harness or software factory (an orchestrator that calls coordinators that call workers). Covers the one front door, deciders vs workers, bounded model/effort/concurrency/time/cost, independent worker context, no self-certified success, least privilege per role, a fixed event vocabulary, provenance on every artifact, a resumable start/cancel/timeout/retry/resume lifecycle, failure memory, KPI cards and a scope gate. Use when you design a harness, add a plugin or agent to one, review why a harness burns tokens or never finishes, or port these rules to a new factory.
---

# Software factory: the rules

A software factory turns a request into checked artifacts with many agents. These rules keep it
cheap, safe, observable and able to finish. They do not depend on one product. Sage is one
implementation (`plugins/boss`); any harness can apply them.

Read this file first. Load a reference only when you need its detail:

| Need | Read |
|---|---|
| Roles, how a coordinator divides work | `references/roles-and-loops.md` |
| How to write a brief (the prompt standard) and what the lint checks | `references/briefs.md` |
| The event vocabulary, the memory layout, KPI formulas | `references/events-and-memory.md` |
| The policy file: tiers, caps, permissions, budgets, decision order | `references/policy.md` |
| Score an existing harness against these rules | `references/checklist.md` |
| Start a new harness | `templates/` (policy, brief, event schema) |

## The shape

```
user ─▶ BOSS (main loop, decides)                       one front door
          │ brief + caps
          ├─▶ COORDINATOR  researcher | planner | executor | reviewer | <plugin lead>
          │      │ brief + caps                           decide, divide, verify; do no work
          │      ├─▶ WORKER (cheap model)  read, search, write, code, test
          │      └─▶ CHECKER (other worker) verifies the maker's output with evidence
          └─▶ asks the user only for scope, money and compliance
policy ── enforced by code on every spawn, model request and tool call
events ── every step appends one event; KPIs, cards, failures and resume read them
```

## The 14 rules

Each rule has a check. A rule with no check in code is a wish.

### 1. One front door
The user talks to one agent: the boss. The boss knows every installed capability from a catalog
and routes the request. The user never picks the subagent.
*Check:* one entry skill or system section; a catalog built from what is installed, not a list in a prompt.

### 2. Deciders do not work; workers do not decide
The boss and the coordinators reason: split, brief, verify, decide. Workers do the work: read,
search, write, code, test. A worker never widens the scope. A decider never edits the product.
*Check:* deciders have no product write tools; workers have no spawn tool unless the policy lists a child.

### 3. Every bound lives in one policy file, enforced by code
Model, effort, concurrent agents, spawn depth, wall time, retries, tokens and money for each role
are in one versioned file. Hooks enforce it on each spawn and each model request. A prompt that
says "use Haiku" is not a bound; the engine did not apply a frontmatter model in at least one audit.
*Check:* change the policy file and the next spawn changes, with no prompt edit.

### 4. Each worker has its own context
A worker gets a brief written for its task: goal, why, inputs (paths), output path, done-when, budget. It gets nothing from
the parent's conversation. It returns at most 8 lines; the detail is in files. Context never
travels as chat; it travels as files.
*Check:* code lints each brief against `references/briefs.md`; replies over the line limit are flagged.

### 5. No agent declares its own success
The maker of an artifact cannot mark it done. A different agent, with a checker role, verifies it
against the done-when list and cites evidence (a test name, a command output, a file:line). The
workflow refuses `done` without a verifier that is not the maker.
*Check:* the step tool rejects `verified_by` equal to a producer or of a non-checker type.

### 6. Least privilege per role
Each role has an allow-list of tools and of write paths. Report-only roles write only reports.
Destructive commands need the user. Credentials never enter a worker brief.
*Check:* a denied call emits `policy.denied` with the rule and the reason.

### 7. Everything is an event
A fixed vocabulary, append-only, one JSON line each:
`workflow.started`, `workflow.step`, `workflow.completed`, `workflow.failed`, `workflow.cancelled`,
`worker.started`, `worker.completed`, `worker.failed`, `worker.time_out`, `worker.retry`,
`worker.progress`, `model.called`, `model.failed`, `tool.called`, `loop.detected`,
`check.started`, `check.passed`, `check.failed`, `check.blocked`, `artifact.created`,
`policy.denied`, `brief.warned`, `hook.error`, `approval.requested`, `approval.resolved`, `limit.warning`,
`budget.exceeded`. Each event carries time and, where they apply, workflow id, agent id, role,
model and cost. These events observe and warn; only policy denies.
*Check:* KPIs, cards and resume read only events and state files, never chat.

### 8. Provenance on every artifact
Each file a workflow writes has a ledger row: path, workflow, step, agent id, agent type, model,
effort, time, size, tool. You can answer "who made this, from what, on which model" for any file.
*Check:* the artifact ledger has a row for each write in the workflow.

### 9. State lives outside the work branch
Workflow state (steps, agents, artifacts, next action) lives in the harness memory, not in the
product branch. A failed or deleted branch loses no progress. The lifecycle is code, not habit:
`start`, `cancel` (denies all further spawns and tool calls of the workflow), `timeout` (a
deadline per worker; tool calls past it are denied so the worker must report), `retry` (bounded,
with model escalation), `resume` (the state file says the next action).
*Check:* kill the session mid-run; a new session resumes from the state file alone.

### 10. Failures are contained and remembered
A failed worker fails its step, not the workflow. Retry at most N times, escalate the tier once,
then ask the user. Every failure writes one row with a reason to the failure memory; the boss
reads the top reasons before it plans, so the factory improves.
*Check:* `failures.jsonl` grows; the same reason does not repeat without a lesson.

### 11. Scope has a gate, research has a stop rule
Research ends when its questions are answered, not when sources run out. A plan freezes a scope
line before build. A change after the freeze is a new, explicit decision. The first build slice
starts within a fixed budget of the plan. A harness that plans forever ships nothing.
*Check:* each workflow has a `done_when`; a research step has a question list and a budget.

### 12. Cost is bounded and visible
Each workflow and each worker has a money cap. Usage is counted per model request and priced from
the policy table. At the cap, spawns stop and the boss asks the user. Cards show cost live.
*Check:* `budget.exceeded` fires before the cap is passed by more than one request.

### 13. Capabilities are plugins, found by a catalog
A new capability (a job-hunt loop, an assessment helper) is a plugin with a lead agent, workers
and one manifest (`references/manifest.md`). Enable it and the boss routes to it from the catalog;
no central file changes, and a manifest cannot raise its own rights. The plugins need a reload
after it, and a new checker can verify steps only after the central `checkers` list names it.
*Check:* add a plugin, run the catalog, and the boss can route to it.

### 14. Runs are reproducible
A workflow records the policy version, the goal, the inputs and the briefs. The same inputs and
policy give the same plan shape. Raw downloads and secrets stay out of version control.
*Check:* the state file names the policy version and every brief path.

## Context and memory: two folders, two jobs

```
context/   what the factory knows about the work (committed)
  registry.json, policy.json
  <project>/ state.md, library/, arch/, epic/          research, design, plan
memory/    what the factory did (events local; lessons committed)
  events/<date>/<session>.jsonl                         every event
  workflows/<id>/workflow.json, artifacts.jsonl, reports/   state, provenance, worker replies
  failures.jsonl, kpi/latest.json                       lessons and KPI snapshot
```

## Apply the rules to a new harness

1. Write the policy from `templates/policy.example.json`: roles, agents, caps, budgets, prices.
2. Put the boss in front: one entry skill and one system section; build the catalog.
3. Add the hooks: spawn (role, caps, tier, deadline, retry), model request (tier), tool call
   (permissions, deadline, cancel, provenance), report (worker end), measure (cost).
4. Emit the event vocabulary; build KPIs and cards from events only.
5. Add the step tool with the maker/checker rule; add cancel and resume.
6. Score the harness with `references/checklist.md`. Fix the lowest score first.
