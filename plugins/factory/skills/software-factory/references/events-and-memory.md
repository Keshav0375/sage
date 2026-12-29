# Events, memory and KPIs

## Event envelope (one JSON line)

```json
{"v":1,"ts":"2026-11-29T18:00:00.000Z","type":"worker.started","session":"s1",
 "workflow":"wf-20261129-1800-ab12","step":"research","agent":"a-7","agent_type":"researcher:web-scout",
 "role":"worker","parent":"a-3","model":"haiku","effort":"low","usd":0,"data":{}}
```

`data` holds the event's own fields. Never put secrets, tool output text or file content in an
event; put a path instead.

## Vocabulary

| Type | When | data |
|---|---|---|
| workflow.started | boss starts a workflow | goal, project, done_when, steps, policy_version |
| workflow.step | a step changes status | percent_done, status, artifacts, verified_by, reason |
| workflow.completed | every step verified | duration_ms, usd |
| workflow.failed | a step failed past retries, or budget | reason |
| workflow.cancelled | user or boss cancels | reason |
| worker.started | an agent started | description, prompt_version, brief_hash; with policy also attempt, route, asked_model, asked_effort, deadline, brief_warnings (count, names; not on built-in agents) |
| brief.warned | the brief lint warned; the spawn went on and the parent gets a note | count, warnings |
| worker.completed | a report arrived, status completed (also a checker that says FAIL) | duration_ms, tokens, reply, claim_only, reply_lines; usd on the envelope |
| worker.failed | status failed, stopped or time_out; a maker that says FAIL; a checker that says FAILED (it could not finish), GAP or HALT | reason, duration_ms, tokens |
| worker.time_out | deadline passed | deadline |
| worker.retry | a spawn with attempt > 1 | attempt, escalated_model |
| worker.progress | every 60 s (option progress_seconds) for each running agent | elapsed_ms, idle_ms, tools, cost_usd, time_share, cost_share |
| model.called | a model request answered | call, duration_ms, wait_ms (first request after the spawn), input, output, cache_read, cost_usd, asked_model, asked_effort |
| model.failed | a model request threw, or no response arrived | call, duration_ms, error |
| tool.called | a tool call ran, any agent and the boss | tool, ok, call (the model request that asked for it), duration_ms, error, path, skill |
| loop.detected | the same agent, tool and input 3 times in its last 10 calls; once per loop | tool, count, input_hash |
| check.started | a checker or boss:reviewer started | checked_step |
| check.passed / check.failed | its reply says PASS, GREEN, CLEAN / FAIL, VERDICT FAILED, RED, BLOCK | verdict, checked_step, defects (only if stated) |
| check.blocked | it decided neither: FAILED as the first word, GAP, HALT, BLOCKED, no verdict, or the run did not complete | verdict, checked_step, defects |
| artifact.created | a file written in a workflow by Write, Edit, NotebookEdit or Bash | path, tool, bytes, outside_write_path |
| policy.denied | any refusal | rule, reason, target |
| approval.requested | boss needs the user | question |
| approval.resolved | the user answered | answer |
| limit.warning | once per limit at 80%: agent_time_min, agent_usd, workflow_usd, workflow_agents | limit, used, cap |
| budget.exceeded | a cap is reached | cap, value |
| hook.error | a hook of the mod failed and let the event through | hook, target, error |

`error` is at most 200 characters, with keys, tokens and passwords of known shapes or under
secret-sounding names redacted; a text over 1000 characters is cut there first. For a failed Bash
call it is only the exit code or error class (plus the first stderr line when the result keeps it
apart); for Edit and Write everything after `String:` is dropped. The loop hash leaves out the Bash
`description`. `prompt_version` is a hash of the agent's definition file, so a
built-in agent has none. Lines written before these fields existed stay valid (`v` is still 1).

## Verdicts

The first word of a reply's first line, through bold and punctuation, is the verdict. A checker may also put
`PASS` or `FAIL` after `CLAIMS` on that line, or write `Verdict: PASS`, `FAIL`, `GREEN` or `RED` (any case) in
the first 5 lines; a `CLAIMS` reply also fails on a line in the first 10 that starts with `FAIL` with a
count above 0 or names a blocker. `FINDINGS`
fails a check when a line is marked 🚨 or ⚠️, passes it when only 💡 or ARCH-GAP lines are marked,
and is blocked otherwise. A failed check cannot be `verified_by` for a `done` step, and goes to
failure memory as `check.failed`.

## Limits of what is seen

- Bash: a written file is found from redirects, `tee`, `sed -i`, `cp`, `mv` (also with `-t dir`)
  and `touch` with literal paths, outside `/tmp`, `/private/tmp` and `/dev`, then confirmed changed on disk. Files written by a script (Python, Node, make), an
  installer, git, variables, globs or a background command are not seen, nor the files inside a
  directory that is copied or moved as a whole.
- A limit warning reaches the agent with its next tool result; an agent that calls no tool sees none.
- Provider retries of a model request are not exposed by the hook API, so they are not recorded.

## Memory layout

```
memory/
  events/<yyyy-mm-dd>/<session>.jsonl   all events (local only)
  workflows/<id>/workflow.json          the state machine: goal, steps, agents, next, status
  workflows/<id>/artifacts.jsonl        provenance ledger
  workflows/<id>/reports/<agent>.md     each worker's reply (local only)
  workflows/<id>/briefs/<agent>.md      the prompt it ran on, known secret shapes redacted (local only)
  failures.jsonl                        one row per failure or failed check: type, agent_type, step, reason
  kpi/latest.json                       KPI snapshot for boards
```

## KPIs (computed from events only)

| KPI | Formula |
|---|---|
| workflows: started, completed, failed, cancelled, active | count by type |
| success rate | completed / (completed + failed) |
| verification rate | steps done with a verifier / steps done |
| workers by role and model | count of worker.started |
| worker failure rate | (failed + time_out) / started |
| retries | count of worker.retry |
| policy denials by rule | count of policy.denied by data.rule |
| cost by workflow, role, model | sum of usd |
| tokens by model | sum of tokens on worker.completed + main measure |
| median worker time | median duration_ms of worker.completed |
| artifacts | count of artifact.created |
| approvals pending | requested - resolved |
| top failure reasons | count of worker.failed + workflow.failed by reason, check.failed by agent |
| model time, errors | median and p95 duration_ms of model.called and model.failed; count of model.failed |
| tool time, errors | median and p95 duration_ms of tool.called; ok = false by tool |
| loops, limit warnings | count of loop.detected, limit.warning |
| first-attempt success, clean or warned brief | worker.completed with no time_out / ended, over attempt 1 agents that have brief_warnings |
| brief warnings | count by name, over those agents |
| check pass rate | check.passed / (passed + failed); blocked is not counted |
