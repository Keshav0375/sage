---
key: "E7-T2"
title: "Spike: Lambda and EventBridge inside the AWS free plan"
type: "spike"
epic: "E7"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: []
arch_refs: ["deep-dive/14-delivery-workflows.md#147-ttl-and-spend-guard-d24-d25", "deep-dive/14-delivery-workflows.md#1411-open-unconfirmed-for-architecture-section-6", "deep-dive/10-open-questions.md#101-phase-0-spikes", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep"]
issue: {"repo":"Keshav0375/FinAdvisor","number":365,"id":7043444436,"node_id":"I_kwDOSfd6OM8AAAABo9Ju1A","url":"https://github.com/Keshav0375/FinAdvisor/issues/365"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Check that a scheduled Lambda can be created and invoked on the free plan, and record whether the layer-2 TTL reaper is built.

## Description
Why: "Bootstrap Lambda on an EventBridge schedule sets every ECS service of the env to 0, and deletes all its ALBs (by the `env` tag) and RDS at TTL + 2 h, so a down GitHub still stops billing | only if Lambda and EventBridge pass the free-plan spike (dev 5); otherwise layer 1 + the two Budgets only" ([14.7](../../../arch/deep-dive/14-delivery-workflows.md#147-ttl-and-spend-guard-d24-d25)). Fallback in 10.1: "GitHub cron reaper only".

Do (under 1 h of work, throwaway Terraform in `terraform/spikes/lambda/`, tag `stack=spike`): create a Python 3.13 arm64 Lambda that logs one line, an EventBridge schedule rule (rate 5 min) targeting it, invoke it once manually and once by schedule; note any free-plan error or block. Destroy everything.

Out of scope: the reaper logic (E7-T20).

## Tests
- Unit: none. A throwaway Lambda that only logs one line; the reaper logic and its tests are E7-T20.
- Integration: none. The spike checks the free plan itself, so only the sandbox account can answer.

## Acceptance criteria
- [ ] Given the spike, then `grep -cE '^(create_allowed|manual_invoke_ok|scheduled_invoke_seen): (yes|no)$' docs/spikes/lambda-eventbridge.md` prints `3`, and the note holds the timestamp of the scheduled log line.
- [ ] Given the note, then `grep -cE '^reaper_layer2 = (enabled|disabled)$' docs/spikes/lambda-eventbridge.md` prints `1`, and ADR-052 has an addendum with the same line (fallback: layer-1 GitHub cron and 2 Budgets only).
- [ ] Given the run ends, then the tagging API returns no resource with `stack=spike` (output pasted in the note).
