---
key: "E9-T3"
title: "Check traces, metrics, logs, alarms, budgets and drift on the live demo"
type: "story"
epic: "E9"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E9-T2", "E7-T3", "E7-T4", "E8-T2", "E8-T3", "E8-T4", "E8-T5", "E8-T6", "E8-T7", "E8-T23"]
arch_refs: ["deep-dive/09-observability.md#91-tracing", "deep-dive/09-observability.md#92-metrics-and-logs"]
issue: {"repo":"Keshav0375/FinAdvisor","number":527,"id":7324018718,"node_id":"I_kwDOSfd6OM8AAAABtIuoHg","url":"https://github.com/Keshav0375/FinAdvisor/issues/527"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
On a live demo env, prove that traces, metrics, logs, the dashboard, alarms, budgets, spend export and drift detection work.
The env is built for this ticket and destroyed at the end.

## Description
Implements the live checks of [9.1 Tracing](../../../arch/deep-dive/09-observability.md#91-tracing) and [9.2 Metrics and logs](../../../arch/deep-dive/09-observability.md#92-metrics-and-logs), and 9.3 to 9.6.

Keshav starts every step. Cost: AWS free plan credits plus OpenAI calls, and two env builds (step 6). Destroy the env in the same session. Report file: `docs/demo/observability.md` in the step PR (ASSUMPTION), with outputs, run links and both ledger totals.

1. `gh workflow run env-up.yml -f env_id=<id> -f corpus=skeleton` and wait for green (E9-T2 has applied `bootstrap` and `github`).
2. Send 20 chat requests with `scripts/smoke/smoke.py` against `public_url` (run it again until 20 turns; it waits on 429). Then run AC1 to AC7.
3. Read the Langfuse units of those turns and commit `docs/spikes/langfuse-units.md`.
4. `python scripts/ops/langfuse_sync.py` once on the real demo project, then once with `--check`. Host and keys come from the environment. Write down the confirmed endpoints.
5. Alarm: `aws cloudwatch set-alarm-state --alarm-name fa-llm-spend --state-value ALARM --state-reason "E9-T3 test"`.
6. Spend carry-over: run the `ledger-import` task (E7-T9) with `["src.llm_gateway.ledger_export","export"]`, note `mtd` (at least 3 ledger rows), `env-down`. Read that object (the `langfuse-units/<YYYY-MM>.json` of AC13). Then `env-up` with a new env id `<id2>`, run the task with `["src.llm_gateway.ledger_export","export","--key","ledger/drill/after-import.jsonl"]`, then `mtd --key ledger/drill/after-import.jsonl`.
7. Drift: `gh workflow run bootstrap.yml` (role `plan-ro`) and `gh workflow run drift.yml`. Then change one ruleset (or branch protection) by hand in GitHub, run `drift.yml`, run `terraform -chdir=terraform/github apply`, run `drift.yml` again.
7b. Budget: first run the `ledger-import` task with `["src.llm_gateway.ledger_export","export"]` and read `langfuse-units/<YYYY-MM>.json` (AC13). Upload `s3://$PERSIST_BUCKET/ledger/drill/budget.jsonl` with one line in the row format of E2-T13: a new uuid `id`, `tenant_id` of the first firm, `turn_id` null, `month` the first day of this month, `estimated` false, `provider` and `model` `drill`, tokens 0, `cost_usd` "4.00". Run the task with `["src.llm_gateway.ledger_export","import","--key","ledger/drill/budget.jsonl"]`. Ask one question not asked before in this env as a user of the first firm, then as a user of the second firm. Then end with `env-down.yml -f env_id=<id2> -f skip_ledger_export=true`, so the drill row never reaches the monthly ledger (ASSUMPTION), and delete the drill object.
8. The sweep.

**When a step fails.** Stop. Open a fix PR with a regression test in the epic that owns the code. Run the step again. This ticket writes no feature code, no test code and no workflow code.

Out of scope: eval scores (E9-T4), prod alarms and prod dashboard (E9-T7).

## Tests
None new. Scripts: `scripts/smoke/smoke.py` (E7-T23), `env-up.yml` (E7-T14), `env-down.yml` (E7-T17), `bootstrap.yml` (E7-T3), `drift.yml` (E7-T4), `scripts/ops/langfuse_sync.py` (E8-T23), the ledger export in `env-down` and `env-up` (E8-T6), `tests/ci/test_langfuse_sync.py::test_recorded_endpoints` (E8-T23).

## Acceptance criteria
- [ ] AC1: `aws xray get-trace-segment-destination` returns `Destination: CloudWatchLogs` and `Status: ACTIVE`. Proof: output in the PR.
- [ ] AC2: one turn has its X-Ray trace with the root and child spans of 9.1.1, the `api` log lines of that turn carry the same `trace_id`, and a search of the `api` and `kong` log groups for each question of `scripts/smoke/questions.json`, one phrase of the static policy and one phrase of the AC2 answer finds 0 lines and no secret, and its Langfuse trace has one plugin generation per `/llm/*` call of the turn and none from the `api` SDK. Proof: trace id, log query and two screenshots or outputs.
- [ ] AC3: `aws cloudwatch list-metrics --namespace FinAdvisor` lists at most 10 distinct metric names, and the dashboard `fa-<env_id>` exists with its widgets (`aws cloudwatch get-dashboard --dashboard-name fa-<id>`). Proof: output in the PR.
- [ ] AC4: `aws cloudwatch describe-alarms --alarm-name-prefix fa-` lists `fa-api-5xx`, `fa-ttft-p95`, `fa-llm-spend`, `fa-outbox-lag`. After step 5 the SNS subscriber receives one message. Proof: output and the message time in the PR.
- [ ] AC5: `aws budgets describe-budgets --account-id <account>` shows the 2 budgets of E7-T3 with the SNS topic as subscriber. Proof: output in the PR.
- [ ] AC6: `aws ecs describe-tasks` shows the `api` task `HEALTHY` (its health check is `/readyz`). Proof: output in the PR.
- [ ] AC7: `test -s docs/spikes/langfuse-units.md` passes; the file has the measured units per request from 20 smoke requests, plugin generations included, against the ~100 per request budget. Proof: the committed file.
- [ ] AC8: the sync and the `--check` run exit 0 on the real demo project, and the confirmed endpoints are written down. `tests/ci/test_langfuse_sync.py::test_recorded_endpoints` passes with those endpoints. Proof: output or run link in the PR.
- [ ] AC9: with 3 or more ledger rows, after `env-down` then `env-up`, the `mtd --key ledger/drill/after-import.jsonl` of step 6 equals the `mtd` noted before `env-down` (the second comes from the new database only), and preflight passed below its thresholds. Proof: both totals and the run links.
- [ ] AC10: the `bootstrap.yml` run reports 0 changes. Proof: job summary link.
- [ ] AC11: `drift.yml` is green with 0 changes on both stacks; red after the hand change of a ruleset (or branch protection); green again after `terraform apply`. Proof: three run links.
- [ ] AC12: at the end `env-down` and the sweep are green with 0 env-tagged and 0 untagged billable resources. Proof: `sweep-report.json`.
- [ ] AC13: the count in `langfuse-units/<YYYY-MM>.json` read in step 7b is at or above the count read after the `env-down` of step 6. Proof: both objects.
- [ ] AC14: the first firm gets `degraded` `retrieval_only` with passages; the second firm gets a live answer. Proof: both SSE outputs.
