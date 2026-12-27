# replan, part E2 (coordinator)
N = memory/workflows/wf-20261227-1442-bb19

| id | worker | files | output | done-when | state |
|---|---|---|---|---|---|
| W1 | ticket-writer sonnet/medium | E2-T1, T3..T9 | those files + N/moves-e2-w1.md | content-rules, ci-rules, Tests sections, T3 ci-kong.yml | running |
| W2 | ticket-writer sonnet/medium | E2-T10..T15 | those files + N/moves-e2-w2.md | same; T14 tracer tests in kong-gate | running |
| W3 | ticket-writer sonnet/medium | E2-T2, E2 epic.md | those files + N/moves-e2-w3.md | complete ticket; "## Workflows" table | running |
| J | coordinator | moves parts | N/moves-e2.md | one row per move | todo |

No separate checker (brief): the scope runs the independent check.
