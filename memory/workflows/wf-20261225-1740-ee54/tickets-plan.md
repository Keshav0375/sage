# Plan: step `tickets` (E2 for arch v3.1)

E = context/finadvisor/epic/E2-llm-gateway. W = memory/workflows/wf-20261225-1740-ee54.

| # | Worker | Inputs | Output | Done-when | State |
|---|---|---|---|---|---|
| S1 | general-purpose, sonnet/medium | origin/master (read-only) | W/e2-code-map.md | every item of the brief has exact paths or "not found" | running |
| S2 | researcher:ticket-writer, sonnet/medium | code map, W/e2-shared.md, rulings, arch | E/tickets T9, T10, T1 | rulings rows applied, anchors resolve | todo |
| S3 | researcher:ticket-writer, sonnet/medium | same | E/tickets T2, T3, T7, T5 | same | todo |
| S4 | researcher:ticket-writer, sonnet/medium | same | E/tickets T11, T12, T8, T4, T6 | same | todo |
| S5 | researcher:ticket-writer, sonnet/low | the 12 tickets | E/epic.md | 12 tickets in build order, v3.1 scope, ADRs, exit criteria | todo |
| S6 | checker: general-purpose, sonnet/medium (wrote nothing) | all 13 files | verdict + script output | brief done-when, each item | todo |

W/e2-shared.md (coordinator): names that two writers must agree on, written after S1.
