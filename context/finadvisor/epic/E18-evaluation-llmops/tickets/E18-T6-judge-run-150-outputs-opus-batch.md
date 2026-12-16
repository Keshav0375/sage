---
key: "E18-T6"
title: "Run the judge over 150 system outputs (Opus batch)"
epic: "E18"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E18-T5"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#133-judge-gate-r2", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "decision-logs.md#adr-050", "decision-logs.md#adr-043"]
issue: {"repo":"Keshav0375/FinAdvisor","number":412,"id":7043490801,"node_id":"I_kwDOSfd6OM8AAAABo9Mj8Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/412"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Implement the judge call and the `judge-calib` suite step that produces ~150 system answers with Opus 5.5 judge outputs, ready for human labelling.

## Description
Implements the Judge (13.1, 13.3): reference-guided, binary, pointwise; `judge(question, answer, reference, evidence) -> {pass: bool, rationale}` as a structured-output auxiliary call (the structured output applies to this aux call only, not the answer call). `JUDGE_MODEL` config; Opus 5.5 for calibration, via Message Batches (ADR-043 batch path), prompt stored Git-canonical under `prompts/judge/<hash>.md`.
`eval run --suite judge-calib` (this ticket covers the collection half): take the 150 verified items, obtain system answers (replay or live as `--llm-mode` says, final pipeline), run the judge, and write `judge-outputs.jsonl` (question, answer, reference, evidence, judge verdict and rationale, `prompt_version`, model) as input to `eval label judge`. Class balance is not enforced here; the CLI split handles it. Cost recorded in the report and counted against `--budget-usd`.
Needs ~150 system outputs, so runs after the skeleton and phase 2 (13.3 Timing).

Out of scope: human labels (E18-T7), TPR/TNR computation (E18-T9), cross-vendor audit (informational, skipped if no $0 provider).

## Acceptance criteria
- [ ] Given a stub batch client, when the judge runs over 150 items, then 150 rows validate against the judge-output schema with a boolean `pass` and non-empty `rationale` (`backend/tests/eval/test_judge.py::test_judge_outputs_shape`).
- [ ] Given a malformed structured response, when parsed, then the item is retried once and then recorded as `error`, never as pass (`test_judge.py::test_malformed_output_not_pass`).
- [ ] Given `--budget-usd` below the estimated cost, when the run starts, then it aborts before any call (`test_judge.py::test_budget_abort`).
- [ ] Given a completed run, when the report is read, then it records `judge_model`, judge `prompt_version` and cost (`test_judge.py::test_report_records_judge_meta`).
