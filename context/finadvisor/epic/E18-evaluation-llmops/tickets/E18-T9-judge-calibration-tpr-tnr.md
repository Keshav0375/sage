---
key: "E18-T9"
title: "Calibrate judge: TPR and TNR >= 0.8 on 150 labels"
epic: "E18"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E18-T7", "E18-T8"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#133-judge-gate-r2", "deep-dive/13-evaluation-and-llmops.md#1310-done-checks", "deep-dive/13-evaluation-and-llmops.md#139-failure-modes", "decision-logs.md#adr-050"]
issue: {"repo":"Keshav0375/FinAdvisor","number":415,"id":7043493636,"node_id":"I_kwDOSfd6OM8AAAABo9MvBA","url":"https://github.com/Keshav0375/FinAdvisor/issues/415"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Compute judge-vs-human TPR, TNR, Wilson CI, phi and Lee-corrected rates on the 150 labels and decide which model may judge online.

## Description
Implements the judge gate (13.3) as `eval run --suite judge-calib` (analysis half; E18-T6 produces the outputs, E18-T7 the labels).
- Gate: TPR >= `JUDGE_TPR_MIN` (0.8) and TNR >= `JUDGE_TNR_MIN` (0.8) as point estimates on pooled dev+test over the 150 labels. Wilson CI informational, phi reported not gating, pass rates Lee-corrected.
- Calibration report (schema of E18-T2) records TPR, TNR, Wilson CI, phi, Lee-corrected rates, judge model, rubric/prompt version, and a `judge_passed` flag written to `eval/judge-status.json` (committed) that E18-T11 and E18-T12 read.
- Online judge choice: re-run the same 150 labels against Haiku 5.5; it becomes the sampled online judge only if it also clears 0.8 / 0.8, otherwise Sonnet 5.5. Record `ONLINE_JUDGE_MODEL` in `eval/judge-status.json`.
- Failure (13.9): below 0.8/0.8 the status stays `judge_passed: false`, the PR gate stays deterministic, and the report lists the disagreeing items for relabel; the bar is never lowered by code.
- Cross-vendor audit (~50 items, Cohen kappa >= 0.6 informational): implemented only if a $0 provider exists, else the report states `cross_vendor: skipped` (UNCONFIRMED provider).
Out of scope: relabelling, rubric rewrites.

## Acceptance criteria
- [ ] Given a synthetic label/judge set with known confusion matrix (TPR 0.85, TNR 0.82), when calibration runs, then `judge_passed` is true and TPR/TNR/phi equal the hand-computed values (`backend/tests/eval/test_calibration.py::test_pass_case`).
- [ ] Given TPR 0.79 or TNR 0.79, when calibration runs, then `judge_passed` is false and disagreeing item ids are listed (`test_calibration.py::test_fail_below_bar_either_axis`).
- [ ] Given a report, when inspected, then it contains Wilson CI, phi and Lee-corrected rates (`test_calibration.py::test_report_fields`).
- [ ] Given Haiku clears 0.8/0.8 and Sonnet is not run, when status is written, then `ONLINE_JUDGE_MODEL` is Haiku; given Haiku fails, then Sonnet (`test_calibration.py::test_online_judge_selection`).
- [ ] Given the committed 150 labels and judge outputs, when `eval run --suite judge-calib` is run, then `eval/judge-status.json` is committed with the real verdict (recorded in the PR).
