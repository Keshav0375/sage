---
key: "E5-T7"
title: "HUMAN: label 150 judge outputs (~3-4 h)"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E5-T6"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#133-judge-gate-r2", "deep-dive/13-evaluation-and-llmops.md#132-golden-set-d15-d16", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness"]
issue: {"repo":"Keshav0375/FinAdvisor","number":413,"id":7043491749,"node_id":"I_kwDOSfd6OM8AAAABo9MnpQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/413"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Keshav gives a pass/fail verdict on 150 judge outputs with `eval label judge`, producing the calibration label file.

## Description
HUMAN work, ~3-4 h (13.2, 13.3: "150 balanced labels, 40-45% dev"). Runs right after phase 2 once the E5-T6 outputs exist. The builder agent cannot do this ticket; it is closed when the data files are merged and the checks below pass.

Steps: `eval label judge --outputs judge-outputs.jsonl --out labels/judge.jsonl` (includes the ~10% repeats), then PR the file. Record in the PR description the intra-rater agreement on the repeat items (Cohen kappa or raw agreement) and the pass/fail class counts; aim for balanced classes (at least ~64 of each class pooled is needed for the 0.8 gate to be meaningful, 13.3). If a class is too thin, add items (more E5-T6 output), do not relabel.
Out of scope: computing TPR/TNR (E5-T9).

## Acceptance criteria
- [ ] Given `labels/judge.jsonl`, when `eval label validate labels/judge.jsonl --expect 150` runs, then exit 0 (150 rows, unique ids, verdict and labeller id on every row, dev/test split present).
- [ ] Given the file, when `scripts/check_judge_labels.py` runs, then exit 0: dev share 40-45%, each class >= 50 pooled rows (script prints counts).
- [ ] Given the repeat items, when `scripts/check_judge_labels.py --intra-rater` runs, then it prints intra-rater agreement and kappa, and the numbers are pasted in the PR description.
- [ ] Given the merge to `main`, when the bootstrap S3 listing is checked, then `labels/judge.jsonl` is present with a matching sha256.
