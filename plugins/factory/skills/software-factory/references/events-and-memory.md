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
| workflow.step | a step changes status | step, status, artifacts, verified_by, reason |
| workflow.completed | every step verified | duration_ms, usd |
| workflow.failed | a step failed past retries, or budget | reason |
| workflow.cancelled | user or boss cancels | reason |
| worker.started | a spawn passed policy | brief summary, deadline, attempt |
| worker.completed | a report arrived, status completed | duration_ms, tokens, usd, first reply line |
| worker.failed | a report with FAILED or status failed/stopped | reason |
| worker.time_out | deadline passed | deadline |
| worker.retry | a spawn with attempt > 1 | attempt, escalated_model |
| tool.called | a tool call of a workflow agent | tool, ok |
| artifact.created | a write or edit in a workflow | path, tool, bytes |
| policy.denied | any refusal | rule, reason, target |
| approval.requested | boss needs the user | question |
| approval.resolved | the user answered | answer |
| budget.exceeded | a cap is reached | cap, value |

## Memory layout

```
memory/
  events/<yyyy-mm-dd>/<session>.jsonl   all events (local only)
  workflows/<id>/workflow.json          the state machine: goal, steps, agents, next, status
  workflows/<id>/artifacts.jsonl        provenance ledger
  workflows/<id>/reports/<agent>.md     each worker's reply (local only)
  failures.jsonl                        one row per failure: type, agent_type, step, reason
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
| top failure reasons | count of worker.failed + workflow.failed by reason |
