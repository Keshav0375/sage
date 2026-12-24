# Roles, briefs and loops

## Roles

| Role | Runs on | Does | Never |
|---|---|---|---|
| boss | strongest model, medium effort | reads the catalog and failure memory, picks coordinators, writes their briefs, verifies their result against the user's ask, records steps, asks the user | edits product files, runs workers directly when a coordinator owns the area |
| scope (optional, for large work) | strongest model, medium effort | owns one part of a step, splits it into tasks, briefs one coordinator per task, returns finished work | briefs workers, declares success |
| coordinator | strongest model, or mid model under a scope | splits its area into worker tasks, writes worker briefs, runs waves, checks each output with a checker, returns one result | writes product files, researches or codes itself |
| worker | cheapest model good enough | one task from one brief; writes its output file; replies in 8 lines | changes scope, spawns agents (unless the policy lists a child), marks its own work done |
| checker | mid model, medium effort | verifies one output against done-when with evidence | fixes what it checks |

Rule of thumb for a tier: put a step on a cheaper model only if a stronger agent checks its output.
Never put a step that decides, declares or verifies on the cheapest model.

## The delegation brief (every spawn)

```
workflow: <id>            step: <step id>          attempt: <n>
role: <worker type>       budget: <usd> / <minutes>
goal: one sentence, the result, not the method
inputs: paths to read (no pasted chat)
output: the one path to write
done-when: 2-6 checks a checker can run
out-of-scope: what not to touch
reply: at most 8 lines; first line DONE <path> or FAILED <reason>
```

The first three lines are machine-read: the policy layer counts attempts and ties events to the
step from them.

## Reply contract (every worker and coordinator)

```
DONE <output path>            or   FAILED <one-line reason>
evidence: <test, command, file:line>     (checkers: per done-when item, met | not met)
open: <questions only the parent can answer>
```

A `FAILED` reply is a result, not an error: the parent records it, retries or escalates.

## How a coordinator divides work

1. **List the questions or deliverables** of its area from the brief's goal and done-when.
2. **Map each to one worker type** from the catalog (the policy says which workers it may spawn).
3. **Order by dependency**; tasks with independent inputs run in the same wave.
4. **Waves**: at most the policy's `max_concurrent` agents at a time; save each wave's outputs as
   files before the next wave.
5. **Check**: every maker output goes to a checker of another type; a `not met` goes back to the
   maker once with the checker's report, then to a stronger tier, then up as `FAILED`.
6. **Return** one reply to the boss: the output paths, the checker evidence, open questions.

## The boss loop

```
read ask → read catalog + failure memory + state → decide area(s) and order
  → workflow_start(goal, done_when, steps)
  → for each step: brief coordinator → wait → verify result matches the ask
       → step(done, artifacts, verified_by=<checker agent>)   or   step(failed, reason) → retry/ask
  → workflow_complete  (refused unless every step is verified)
  → KPI card in chat
```

The boss asks the user only about scope, money or compliance. Evidence answers the rest.

## Standard pipeline for a product

| User says | Boss sends | Coordinator uses workers | Output |
|---|---|---|---|
| research X | researcher | web scout, docs reader, paper scout, reference scout, page reader; skeptic checks | `context/<p>/library/` |
| design the architecture | designer | solution architects (2-3), skeptic, arch writer; validation pass checks | `context/<p>/arch/` |
| create epics and tickets | planner | ticket writers, publisher; structure check | `context/<p>/epic/` + GitHub Project, design linked in each issue |
| build epic E | executor | fetcher, brancher, editor, runner | branch + PR per ticket |
| review | reviewer | code reviewer, security reviewer, warden, verifier | verdict per ticket |
| find jobs, fix resume | the plugin's lead | the plugin's workers | the plugin's files |
