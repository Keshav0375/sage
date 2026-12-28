---
key: "E5-T4"
title: "Build labelling CLI: span-verify and judge-label modes"
type: "story"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E5-T2"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#131-components", "deep-dive/13-evaluation-and-llmops.md#132-golden-set-d15-d16", "deep-dive/13-evaluation-and-llmops.md#133-judge-gate-r2", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness"]
issue: {"repo":"Keshav0375/FinAdvisor","number":410,"id":7043488770,"node_id":"I_kwDOSfd6OM8AAAABo9McAg","url":"https://github.com/Keshav0375/FinAdvisor/issues/410"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Provide a terminal CLI with a span-verify mode and a judge-label mode that write validated `labels/*.jsonl` files, plus the label validator the human tickets use.

## Description
Implements "Labelling tools" (13.1): a CLI for span verification, writing `labels/*.jsonl` to git. (The Langfuse annotation queue, 1 on Hobby, is an optional alternative for judge labels; the CLI is the required path.)

- `eval label span-verify --candidates golden-candidates.jsonl --out labels/span-verify.jsonl`: shows question, candidate evidence span in its source chunk, and accepts keys: accept, edit span, mark unanswerable, reject. Resumable (skips ids already labelled); stable ordering; writes after every item so a crash loses nothing. Rows: `item_id`, `verdict`, `span` (when accepted/edited), `labeller`, `ts`.
- `eval label judge --outputs judge-outputs.jsonl --out labels/judge.jsonl`: shows question, system answer, reference, evidence; verdict `pass`/`fail` plus optional note. Dev/test split flag assigned at write time (40-45% dev, rest test, balanced classes as far as available), seeded for determinism. Includes a repeat-item mechanism (re-presents a seeded 10% sample later) so intra-rater agreement can be computed.
- `eval label validate labels/<file> --expect N`: exit 0 only if N rows, unique item ids, each row has a verdict and `labeller`, and (judge mode) a dev/test split field.
- Check scripts used by the human tickets: `scripts/check_golden_verified.py` (exactly 150 `verified: true` items, each with a span or unanswerable flag) and `scripts/check_judge_labels.py [--intra-rater]` (dev share 40-45%, each class >= 50 pooled rows, prints counts, intra-rater agreement and kappa on the repeats); both exit non-zero on violation.
- Pure file I/O, no LLM calls, no network.

Out of scope: the labelling itself (E5-T5, E5-T7), calibration math (E5-T9).

## Tests
- Unit: `backend/tests/eval/test_label_cli.py`.
- Integration: none. The CLI and the check scripts do file I/O only.

## Acceptance criteria
- [ ] Given scripted stdin answering 5 candidates, when span-verify runs, then 5 rows are written with verdict and labeller (`backend/tests/eval/test_label_cli.py::test_span_verify_writes_rows`).
- [ ] Given a file with 3 of 5 items labelled, when the CLI restarts, then only the remaining 2 are shown (`test_label_cli.py::test_resume_skips_done`).
- [ ] Given 150 judge items, when the split is assigned twice with the same seed, then the dev share is 40-45% and both runs are identical (`test_label_cli.py::test_split_is_deterministic`).
- [ ] Given a file with a duplicate id, a missing verdict, a missing labeller or a wrong row count, when `eval label validate --expect N` runs, then exit non-zero (`test_label_cli.py::test_validate_rejects_bad_files`, parametrised); a good file exits 0.
- [ ] Given judge mode with repeats enabled, when run, then ~10% of items reappear and are flagged `repeat: true` (`test_label_cli.py::test_repeat_items_flagged`).
- [ ] Given a label fixture violating each rule (verified count != 150, dev share 50%, a class with 10 rows), when the two check scripts run, then each exits non-zero; a good fixture exits 0 (`test_label_cli.py::test_check_scripts`, parametrised).
