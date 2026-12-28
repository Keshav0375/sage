---
key: "E5-T5"
title: "HUMAN: span-verify 150 core golden items (~6 h)"
type: "story"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E5-T3", "E5-T4"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#132-golden-set-d15-d16", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness"]
issue: {"repo":"Keshav0375/FinAdvisor","number":411,"id":7043489810,"node_id":"I_kwDOSfd6OM8AAAABo9MgEg","url":"https://github.com/Keshav0375/FinAdvisor/issues/411"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Keshav verifies the evidence spans of 150 core items with the E5-T4 CLI and the verified golden set is merged to `eval/golden/`.

## Description
HUMAN work, ~6 h serial (13.2: "Human-verified core: 150 items with verified evidence spans"). Schedule it right after `golden-gen` (13.2 Schedule). The verification is human work. The only code is the mirror command `scripts/mirror_eval_data.py` (name is an ASSUMPTION): it uploads `eval/golden/` to `golden/` in `PERSIST_BUCKET` and compares sha256. This ticket tests the command against a stubbed S3.

Steps: run `golden-gen` (E5-T3), pick 150 candidates across all three jurisdictions (>= 30 per slice kept in the full set) and many clusters, run `eval label span-verify`, then open a PR adding `labels/span-verify.jsonl` and the merged `eval/golden/*.jsonl` (400 items, 150 with `verified: true`). The golden set is git canonical; that command mirrors it to bootstrap S3.
Out of scope: judge labels (E5-T7), changing validator rules; live run: E9-T4 (the mirror to the real bucket).

## Tests
- Unit: `backend/tests/eval/test_committed_labels.py` (the validator test of the committed `labels/span-verify.jsonl` and `eval/golden/`).
- Integration: `backend/tests/eval/test_mirror_eval_data.py` (stubbed S3).

## Acceptance criteria
- [ ] Given `labels/span-verify.jsonl`, when `eval label validate labels/span-verify.jsonl --expect 150` runs, then exit 0 (every row has a verdict and labeller id).
- [ ] Given `eval/golden/`, when `eval golden validate eval/golden/` runs, then exit 0 (>= 80 clusters, <= 5 per cluster, slices >= 30, spans or unanswerable on every item).
- [ ] Given the golden files, when counted, then exactly 150 items have `verified: true` and each carries a non-empty evidence span or `unanswerable: true` (`scripts/check_golden_verified.py` exits 0; command output recorded in the PR).
- [ ] Given a stubbed S3, when the mirror command runs on `eval/golden/`, then `golden/` holds the same files with matching sha256, and with `PERSIST_BUCKET` unset it uploads nothing and says so (`backend/tests/eval/test_mirror_eval_data.py::test_mirror_golden`).
- [ ] Given the committed `labels/span-verify.jsonl` and `eval/golden/`, when the test runs the label validator (`--expect 150`), the golden validator and `check_golden_verified.py` on them, then all pass (`backend/tests/eval/test_committed_labels.py::test_span_verify_files`).
