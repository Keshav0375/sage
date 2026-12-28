---
key: "E9"
title: "End-to-end demo"
phase: 4
phase_name: "Demo"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0", "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/13-evaluation-and-llmops.md#136-release-gate", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone", "deep-dive/09-observability.md#91-tracing"]
issue: {"repo":"Keshav0375/FinAdvisor","number":525,"id":7324017277,"node_id":"I_kwDOSfd6OM8AAAABtIuifQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/525"}
updated: "2026-12-27"
---
## Summary
Run the whole system end to end, record the demo, then the paid production runs.

## Goal
Lane L-DEMO: show that what E2 to E8 built works as one system on AWS. **E9 writes no feature code.** It runs what exists. A defect is a fix PR with a regression test in the epic that owns the code, then the step runs again.

## Scope
Tickets, in build order. The demo is E9-T1 to E9-T6. Production, paid, is E9-T7 to E9-T11 and needs the paid production account. **The demo does not wait for production.**

Demo:
- E9-T1 Run the full stack locally: all tests, coverage and Playwright with real OpenAI
- E9-T2 Bring up the demo on AWS, run the smoke test, destroy, prove nothing is left
- E9-T3 Check traces, metrics, logs, alarms, budgets and drift on the live demo
- E9-T4 Run the full evaluation and the release gate on the live demo
- E9-T5 Run the demo drills: rollback, reindex, erasure, TTL reaper
- E9-T6 Record the end-to-end demo: login, cited answer, refusal, trace, deploy, rollback

Production, paid:
- E9-T7 Production, paid: first deploy from the runbook
- E9-T8 Production, paid: domain cutover and edge tests
- E9-T9 Production, paid: restore drill
- E9-T10 Production, paid: load test
- E9-T11 Production, paid: rollback drill

Out of scope: new features, new tests, new workflows (E2 to E8), real clients, a second region.

## ADRs
ADR-052 (dispatch workflows), ADR-059 (demo and prod), ADR-074 (rollback and deploy order), ADR-075 (demo runs the real Kong path), ADR-078 (frontend and backend are separate), ADR-079 (one workflow for one job).

## Exit criteria
Demo (E9-T1 to E9-T6):
- All tests, the coverage gate and Playwright pass on the local stack with real OpenAI (E9-T1).
- The demo comes up, the smoke test is green, it is destroyed and `sweep` finds nothing (E9-T2).
- Traces, metrics, logs, alarms, budgets and drift are checked on the live demo (E9-T3).
- The full evaluation runs on the live demo and the release gate verdict is `pass` (E9-T4).
- The drills pass: auto destroy, TTL reaper, rollback, secret change and revert, one side alone, reindex, erasure (E9-T5).
- The recording exists and the env is destroyed (E9-T6).

Production, paid (E9-T7 to E9-T11):
- The first prod deploy from the runbook passes (E9-T7).
- The domain cutover and edge tests pass (E9-T8).
- The restore drill (E9-T9), the load test (E9-T10) and the rollback drill (E9-T11) pass before launch.
