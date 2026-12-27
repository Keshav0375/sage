---
key: "E8-T26"
title: "Run the rollback drill (launch gate)"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E8-T25", "E8-T21"]
arch_refs: ["deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order"]
issue: {"repo":"Keshav0375/FinAdvisor","number":511,"id":7315821830,"node_id":"I_kwDOSfd6OM8AAAABtA6VBg","url":"https://github.com/Keshav0375/FinAdvisor/issues/511"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A rollback drill brings `api`, `worker`, `kong` and the SPA back to the last good version in the written time, before real users get the product.

## Description
For: prod profile. The demo works without this ticket. Why (15.6): "a rollback drill is part of the prod launch gate".

Build:
1. Rollback drill (part of the launch gate): This ticket decides the objects and the pass rule. Decide them from the table of 15.5 and write them in `docs/runbooks/launch-gate.md` before the drill. It uses `deploy-demo` with a bad image; a passed prod version is rolled back to only with `deploy-prod` and a manifest version id.

Failure: an object that does not come back in time fails the gate: no launch; the fix is a new ticket and the drill runs again.

Out of scope: the load test (E8-T25), the restore drill (E8-T23).

## Acceptance criteria
- [ ] Given `docs/runbooks/launch-gate.md` with the drill objects and pass rule, when the drill runs, then every object returns to its last good version within the written rule (run links in the PR). The list holds at least `api`, `worker`, `kong`, SPA; pass = each runs the previous digest or zip within the 15.5 time (10, 10, 12, 5 min); each other 15.5 row names the ticket test that covers it.
