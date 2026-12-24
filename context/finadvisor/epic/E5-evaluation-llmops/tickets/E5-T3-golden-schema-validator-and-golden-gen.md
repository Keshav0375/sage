---
key: "E5-T3"
title: "Add golden schema, validator and golden-gen (Opus batch)"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T4", "E4-T5", "E4-T6", "E5-T2"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#132-golden-set-d15-d16", "deep-dive/13-evaluation-and-llmops.md#1310-done-checks", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "decision-logs.md#adr-050", "decision-logs.md#adr-043"]
issue: {"repo":"Keshav0375/FinAdvisor","number":408,"id":7043486833,"node_id":"I_kwDOSfd6OM8AAAABo9MUcQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/408"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Define the golden-item schema, a validator that enforces the set's shape, and the env-less `golden-gen` workflow that produces ~600 candidates through the Message Batches API.

## Description
Implements 13.2 and the golden validator done-check (13.10).

Schema (`eval/golden/schema.json`, JSONL items): `id`, `question`, `jurisdiction` (US/EU/UK), `cluster_id` (provision = CFR section, EU article/annex, UK SI provision, or one fund), `evidence_spans` (chunk/document ref + offsets) or `unanswerable: true`, `reference_answer`, `source` (S1-S5), `verified: bool`. Public-corpus and synthetic items only; private publisher items are dropped (R3).
Validator `eval golden validate [path]` (`GOLDEN_PATH=eval/golden/`): >= 80 clusters, <= 5 items per cluster, >= 30 items per jurisdiction slice, every item has evidence spans or the unanswerable flag. Exit non-zero with the failing rule.
`golden-gen` workflow (`.github/workflows/golden-gen.yml`, inputs `n_candidates` default 600, `batch` default true): Opus 5.5 generates candidates from the corpus with the S5 seed (batch per ADR-043 for the Opus batch path); Sonnet 5.5 closed-book x3 drops items answerable without evidence; Haiku 5.5 entailment filter; output `golden-candidates.jsonl` as workflow artifact. Unanswerable items (~15%, ASSUMPTION) attach to the nearest provision cluster. Honeytoken strings per firm are carried for leak probes. Spend counted against `budget_usd`.
Generation is a pure function of an injected LLM client so tests run with a stub.

Out of scope: human verification (E5-T4/T5), the committed 400-item set itself (produced when the workflow is run and the verified PR merges).

From E1: the gate fit on the real golden set is a criterion of E5-T10, not of this ticket, because the verified set is merged by E5-T5, which depends on this ticket.

## Acceptance criteria
- [ ] Given a fixture set of 400 items in 80 clusters, when `eval golden validate` runs, then exit 0 (`backend/tests/eval/test_golden_validator.py::test_valid_set_passes`).
- [ ] Given 79 clusters, or a cluster with 6 items, or a jurisdiction slice with 29 items, or an item with neither spans nor unanswerable flag, when validated, then exit non-zero naming the rule (`test_golden_validator.py::test_rejects_each_violation`, parametrised).
- [ ] Given a stub batch client and a 600-candidate response, when golden-gen runs, then the closed-book and entailment filters drop the stubbed answerable-without-evidence and unentailed items and the output validates against the schema (`backend/tests/eval/test_golden_gen.py::test_filters_and_output`).
- [ ] Given `batch=true`, when golden-gen runs, then the Opus calls go through the batch client, not the sync client (`test_golden_gen.py::test_uses_batch_api`).
- [ ] Given a private-publisher item in the candidates, when filtered, then it is absent from the output (`test_golden_gen.py::test_private_items_dropped`).
