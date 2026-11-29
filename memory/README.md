# memory/

What the factory did. `context/` is what it knows about the work; `memory/` is the record of the
work itself. The boss mod (`plugins/boss`) writes everything here except `resume/`.

```
memory/
  events/<yyyy-mm-dd>/<session>.jsonl   every event, one JSON line each (local only, git-ignored)
  workflows/<id>/
    workflow.json                       the state machine: goal, done_when, steps, agents, cost, next
    artifacts.jsonl                     provenance: one row per file written (path, agent, model, step)
    reports/<agent>.md                  each worker's reply (local only, git-ignored)
  failures.jsonl                        one row per failure with its reason; the boss reads the last
                                        rows before it plans, so the same failure does not repeat
  kpi/latest.json, board.html           the KPI snapshot and the HTML board (local only, git-ignored)
  resume/                               gimme-job data: facts, versions, runs, market
```

## Events
The vocabulary and the envelope are in
`plugins/factory/skills/software-factory/references/events-and-memory.md`:
`workflow.started|step|completed|failed|cancelled`, `worker.started|completed|failed|time_out|retry`,
`tool.called`, `artifact.created`, `policy.denied`, `approval.requested|resolved`,
`budget.exceeded`. An event never holds a secret, tool output or file content; it holds a path.

## See it
- In chat: type `/kpi [overview|workflow|cost|workers|policy|failures|all]`, or the boss calls
  `mcp__boss__kpi`; both draw the card in the chat.
- Beside the chat: `/sage-board` opens the board pane.
- In a browser: `python3 plugins/boss/scripts/board.py` writes `memory/kpi/board.html`.
