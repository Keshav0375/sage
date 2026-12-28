---
key: "E5-T11"
title: "Add the per-tenant exact-scan check, the C3 run and the C5 arm"
type: "story"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E5-T10", "E1-T7", "E1-T8", "E4-T10"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#134-arm-set-and-ladder", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/13-evaluation-and-llmops.md#1310-done-checks", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness", "deep-dive/13-evaluation-and-llmops.md#1313-eval-spend-project-budget-role-and-spend-file-d45-d50", "deep-dive/12-ai-system.md#1211-confidence-gate-d7", "decision-logs.md#adr-076-rag-recall-check-per-tenant-and-unsupported-quote-class", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#512-vector-index-fts-and-the-hybrid-statement-d12"]
issue: {"repo":"Keshav0375/FinAdvisor","number":485,"id":7315802563,"node_id":"I_kwDOSfd6OM8AAAABtA5Jww","url":"https://github.com/Keshav0375/FinAdvisor/issues/485"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
`eval run --suite ladder` also compares each firm's recall with an exact scan (C1), counts real quotes that do not support the sentence (C3) and has one exploratory arm with one extra retrieval after a gate refusal (C5).

## Description
RAG checks C1, C3 and C5 (ADR-076, 13.4, 13.5). They run with the ladder, on a retrieval or index change. Flag names are an ASSUMPTION.
1. C1, per-tenant recall (`--tenant-recall`, about $0 a month, ESTIMATE): for each firm, compare the HNSW + RLS results with an exact scan (no HNSW index) under the same RLS and filters. Run the smallest tenant, the strictest tier (tier 1, fewest rows, ASSUMPTION) and a past `as_of`. This ticket builds the fixture: a committed build with about 30% superseded rows (closed `system_range`, ASSUMPTION). The report lists recall@6 against the exact scan and retrieval p95 for each firm. A tenant is a miss when recall@6 is below 0.95 (ASSUMPTION) or retrieval p95 is above its latency budget in 12.2 (ASSUMPTION). A miss for any tenant is the partition trigger, next to the chunk count. Fix order: iterative scan (already set), partial index on current rows, exact scan for small tenants, LIST partitions. This ticket measures; it builds none of the fixes.
2. C3, unsupported-quote run (`--unsupported-quotes`, about $0.18 per 400 answers, ESTIMATE): over final-pipeline answers with their cited quotes, `gpt-6-luna` on `/llm/aux` counts each sentence whose quote is real but does not support it. It fills `unsupported_quote` of E5-T2. Report only: no threshold, no gate change. The spend rule of E5-T10 applies.
3. C5, one test arm, exploratory, adopted only on a win: one extra retrieval after a gate refusal, as a flagged eval arm. It changes neither the data model nor the product retrieval path.

The spend rule is the one of E5-T10 (`budget_usd`, spend file).
The harness, the exploratory guard and the summary are those of E5-T10.

Out of scope: a fix for a miss (this ticket measures), a new threshold or gate change, answer/judge metrics other than the C3 count.

## Tests
- Unit: `backend/tests/eval/test_unsupported_quote.py` (stub judge), `backend/tests/eval/test_ladder.py`.
- Integration: `backend/tests/eval/test_tenant_recall.py` (marker `integration`, Postgres with pgvector).

## Acceptance criteria
- [ ] Given the fixture, then 25% to 35% of its chunk rows are superseded and the exact-scan query plan uses no HNSW index (`backend/tests/eval/test_tenant_recall.py::test_fixture_and_exact_plan`).
- [ ] Given a stubbed HNSW leg that drops one row of the smallest firm, when `--tenant-recall` runs, then the report lists every firm for the tier 1 and past `as_of` cases, that firm has recall below 1.0, and no row of another firm appears (`test_tenant_recall.py::test_miss_is_reported_per_tenant`).
- [ ] Given scripted results where one firm has recall@6 of 0.94, one has p95 above the latency budget and one has 0.95 within budget, when `--tenant-recall` runs, then the first two are marked a miss and the third is not (`backend/tests/eval/test_tenant_recall.py::test_miss_rule`).
- [ ] Given the run on the fixture, then the committed summary has recall@6 and p95 for each firm (`test_tenant_recall.py::test_summary_has_each_firm`).
- [ ] Given a stubbed judge and answers with one supported sentence, one real but unsupported quote and one quote that is not in the passage, when `--unsupported-quotes` runs, then the count is 1, the call goes to `/llm/aux` with `gpt-6-luna`, and the thresholds file is unchanged (`backend/tests/eval/test_unsupported_quote.py::test_class_count`).
- [ ] Given the C5 arm, when the ladder runs, then it is marked `exploratory: true` with its declared metric, the extra retrieval runs only after a gate refusal, and no default or migration changes (`backend/tests/eval/test_ladder.py::test_c5_extra_retrieval_arm`).
