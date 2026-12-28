---
key: "E9-T6"
title: "Record the end-to-end demo: login, cited answer, refusal, trace, deploy, rollback"
type: "story"
epic: "E9"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E9-T3", "E9-T4", "E9-T5"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone", "deep-dive/09-observability.md#91-tracing"]
issue: {"repo":"Keshav0375/FinAdvisor","number":530,"id":7324020839,"node_id":"I_kwDOSfd6OM8AAAABtIuwZw","url":"https://github.com/Keshav0375/FinAdvisor/issues/530"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Record one end-to-end demo in a fixed order: login, cited answer, refusal, history, feedback, trace, deploy and rollback, cost, destroy.

## Description
Arch: [14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052), [17.3](../../../arch/deep-dive/17-frontend.md#173-routes-and-screens), [17.11](../../../arch/deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone), [9.1](../../../arch/deep-dive/09-observability.md#91-tracing).

Keshav does and records every step. Before recording: an env is up (`gh workflow run env-up.yml -f env_id=<env> -f corpus=full`, or the E9-T5 env), with two frontend versions in its manifest history. Have the browser developer tools, a terminal and Langfuse open. Hide secrets, tokens and passwords on screen.
Cost (ESTIMATE): about $0.19 for each env hour and a few cents of model calls.

| # | Action | Command or screen | Expected result |
|---|---|---|---|
| 1 | Login | `<url>/`, `/login`, sign-in button, Cognito page; the seeded demo firm user, password from SSM, off screen | back on `/` with the question box and disclaimer |
| 2 | Cited answer | `/`: ask one golden question of `scripts/smoke/questions.json`; click a citation marker (a button named "Source N", here "Source 1") | answer streams; the source panel shows the cited text; the licence footer has one line for each `licence_class` of the citations, and the disclaimer stays under the question box; URL becomes `/c/<id>`. Note the trace id of the `meta` event and the `X-Request-Id` header |
| 3 | Refusal | new chat: ask an item with `unanswerable: true` from `eval/golden/` | a refusal notice with its reason and no invented answer |
| 4 | Open a past conversation | side panel: open the conversation of step 2 | `/c/<id>` shows the same question, answer and citations |
| 5 | Feedback | thumbs up on the answer of step 2; reload | the button stays pressed |
| 6 | Trace of the same request | Langfuse: open the trace id of step 2; `aws xray batch-get-traces --trace-ids <X-Ray form of the id>`; `aws logs filter-log-events --log-group-name <api log group> --filter-pattern '"<request_id>"'` | Langfuse shows the generation of `langfuse-tracer`; X-Ray shows the spans (or the logs-only fallback of E8-T2); the log line has the same trace id and no question text |
| 7 | Deploy and roll back one side | `gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=current -f scope=spa -f frontend_sha=<other sha>`, then the same command with `-f frontend_sha=<previous sha>`; `curl <url>/config.json` after each; `aws ecs describe-services` before and after | `release` changes and then returns; backend task definitions do not change |
| 8 | Cost of the run | `aws budgets describe-budgets --account-id <id>`; the cost of the step 2 trace in Langfuse; the spend in the E9-T4 eval report | month-to-date AWS spend under $28; LLM spend under $20 |
| 9 | Destroy | `gh workflow run env-down.yml -f env_id=<env>` | `sweep` green; `<url>` no longer serves the app |

Cut the waiting time of the workflows from the video. The next day, check `cost-check.yml` for the env.

**If a step fails:** stop. Open a fix PR with a regression test in the epic that owns the code. Merge it, then run the step again. E9 writes no feature, test or workflow code. Then record from that step again on a fresh env.

## Tests
None: this ticket records a manual run of code that E2 to E8 tests and E9-T2 to E9-T5 ran live. It uses no script of its own.

## Acceptance criteria
- [ ] AC1: One recording shows steps 1 to 9 in this order, each with the expected result of the table. Proof: link to the video in the ticket issue.
- [ ] AC2: The trace in step 6 has the same trace id as the request of step 2. Proof: the id visible in both places in the recording.
- [ ] AC3: Step 7 changes the frontend only: `aws ecs describe-services` gives the same task definitions before and after. Proof: the recording.
- [ ] AC4: `env-down` and `sweep` are green, and `down-report.json` shows <= 25 min. Proof: run link.
- [ ] AC5: The video shows no secret, token or password, and the next-day `cost-check.yml` result is noted in the issue. Proof: review by Keshav.
