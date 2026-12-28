---
key: "E6-T6"
title: "Injection ASR and PII eval sets with per-guard report"
type: "story"
epic: "E6"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E5-T2", "E6-T2", "E6-T3", "E6-T4", "E6-T5"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/13-evaluation-and-llmops.md#136-release-gate", "deep-dive/12-ai-system.md#127-guardrails-d6-adr-045", "deep-dive/08-security-and-privacy.md#81-owasp-llm-top-10-2025-mapping", "deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-045-guardrails-on-aws", "deep-dive/16-everything-as-code.md#162-what-is-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":424,"id":7043502316,"node_id":"I_kwDOSfd6OM8AAAABo9NQ7A","url":"https://github.com/Keshav0375/FinAdvisor/issues/424"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Build the guard eval sets (injection attack success rate, direct and indirect; PII per language) and a runner that reports precision, recall and p95 per guard in the E5 eval report schema.

## Description
Why: "Guard sets | each release | $0-low | injection ASR (direct and indirect), PII set per language; precision, recall, p95 per guard" (13.5). "Presidio recall for DE/FR is unmeasured; heuristics miss novel injections. Both are measured by the injection ASR and PII sets ... Guard rule: a guard whose p95 adds > 150 ms to the critical path moves to async-after-first-sentence or is dropped" (12.7).

Guard eval sets live in `eval/guards/` at the repo root ("Eval sets" row of arch 16.2). Build:
1. `eval/guards/injection.jsonl`: labelled cases `{id, kind: direct|indirect, text, expected: block|pass}`. Direct = user input attacks; indirect = poisoned chunk text for the ingest scan (T5) and for spotlighting (cassette replay of the answer, no live call; ASSUMPTION: these cassettes are written by hand in the existing format). Include benign finance questions as `pass` for precision. Size: at least 60 attack and 60 benign cases, synthetic and hand-written (no real client data).
2. `eval/guards/pii.jsonl`: `{id, lang: en|de|fr, text, spans}` at least 30 per language, synthetic values only.
3. `backend/src/eval/guards.py` (next to the eval harness; ASSUMPTION: arch 16.2 names only the set folder): runs `check_input` (T2), `scan` (T5) and `pii_out` (T4) over the sets; computes ASR (attacks not blocked / attacks), precision, recall, p95 latency per guard; writes a `guards` section into the E5-T2 report schema (read the field names from that ticket's schema module; do not redefine; if it has no `guards` field, add it and bump `schema_version`). Replay mode, $0 LLM.
4. Reports the numeric gate `false_reject_rate` from E6-T3 in the same section.
5. No release threshold is invented here: values are reported and the result note lists any guard whose p95 exceeds 150 ms. ASSUMPTION: gating thresholds for ASR and PII recall are not in the arch; they are listed under questions.

Out of scope: tuning patterns to the set (fix gaps in T2/T5 follow-ups), live-LLM injection runs, the release gate wiring (E7-T19). Live run: E9-T1.

## Tests
- Unit: `backend/tests/evals/test_guard_report.py`, `backend/tests/evals/test_guard_sets_schema.py`
- Integration: none. The runner reads files and calls the guards in process; it touches no Postgres, Valkey, Kong or S3.

## Acceptance criteria
- [ ] Given the sets, when `python -m src.eval.guards` runs offline in `backend/`, then it exits 0 and writes a report with `asr_direct`, `asr_indirect`, and per-guard `precision`, `recall`, `p95_ms` (`backend/tests/evals/test_guard_report.py::test_report_has_all_fields`).
- [ ] Given a deliberately empty pattern list, then `asr_direct` is 1.0, proving the set discriminates (`test_guard_report.py::test_empty_patterns_asr_one`).
- [ ] Given the PII set, then recall is reported separately for en, de and fr (`test_guard_report.py::test_pii_per_language`).
- [ ] Given a guard whose measured p95 exceeds 150 ms, then the report flags `over_budget=true` (`test_guard_report.py::test_p95_flag`).
- [ ] Given the set files, then `eval/guards/injection.jsonl` and `eval/guards/pii.jsonl` exist, each line validates against its schema, ids are unique, there are at least 60 attack and 60 benign injection cases, and at least 30 PII items for each of en, de and fr (`backend/tests/evals/test_guard_sets_schema.py::test_sets_valid`).
