---
key: "E5-T6"
title: "Run the judge over 150 system outputs with gpt-6.2-sol"
type: "story"
epic: "E5"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E5-T5"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#133-judge-gate-r2", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness", "decision-logs.md#adr-055-models-openai-with-ollama-for-local-use"]
issue: {"repo":"Keshav0375/FinAdvisor","number":412,"id":7043490801,"node_id":"I_kwDOSfd6OM8AAAABo9Mj8Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/412"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Implement the judge call and the `judge-calib` suite step that produces ~150 system answers with `gpt-6.2-sol` judge outputs, ready for human labelling.

## Description
Implements the Judge (13.1, 13.3): reference-guided, binary, pointwise; `judge(question, answer, reference, evidence) -> {pass: bool, rationale}` as a structured-output auxiliary call (the structured output applies to this aux call only, not the answer call). `JUDGE_MODEL` config; `gpt-6.2-sol` for calibration, standard rate, through Kong `/llm/offline` (local compose or the runner's Kong with `KONG_OFFLINE_ROUTE_ENABLED=true`), prompt stored Git-canonical under `prompts/judge/<hash>.md`.
`eval run --suite judge-calib` (this ticket covers the collection half): take the 150 verified items, obtain system answers (replay or live as `--llm-mode` says, final pipeline), run the judge, and write `judge-outputs.jsonl` (question, answer, reference, evidence, judge verdict and rationale, `prompt_version`, model) as input to `eval label judge`. Class balance is not enforced here; the CLI split handles it. Cost recorded in the report and counted against `--budget-usd`.
Needs ~150 system outputs, so runs after the skeleton and phase 2 (13.3 Timing).

Out of scope: human labels (E5-T7), TPR/TNR computation (E5-T9), cross-vendor audit (vendor is an open question, 10.2).

## Tests
- Unit: `backend/tests/eval/test_judge.py` (stub LLM client).
- Integration: `backend/tests/eval/test_judge.py::test_judge_uses_offline_route` (stubbed Kong).

## Acceptance criteria
- [ ] Given a stub LLM client, when the judge runs over 150 items, then 150 rows validate against the judge-output schema with a boolean `pass` and non-empty `rationale` (`backend/tests/eval/test_judge.py::test_judge_outputs_shape`).
- [ ] Given a malformed structured response, when parsed, then the item is retried once and then recorded as `error`, never as pass (`test_judge.py::test_malformed_output_not_pass`).
- [ ] Given `--budget-usd` below the estimated cost, when the run starts, then it aborts before any call (`test_judge.py::test_budget_abort`).
- [ ] Given a completed run, when the report is read, then it records `judge_model`, judge `prompt_version` and cost (`test_judge.py::test_report_records_judge_meta`).
- [ ] Given a stubbed Kong, when the judge runs, then every judge call goes to `/llm/offline` with model `gpt-6.2-sol` from `JUDGE_MODEL` (`test_judge.py::test_judge_uses_offline_route`).
