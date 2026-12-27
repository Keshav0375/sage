---
key: "E6-T6"
title: "Injection ASR and PII eval sets with per-guard report"
epic: "E6"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E5-T2"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/13-evaluation-and-llmops.md#136-release-gate", "deep-dive/12-ai-system.md#127-guardrails-d6-adr-045", "deep-dive/08-security-and-privacy.md#81-owasp-llm-top-10-2025-mapping", "deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-045-guardrails-on-aws"]
issue: {"repo":"Keshav0375/FinAdvisor","number":424,"id":7043502316,"node_id":"I_kwDOSfd6OM8AAAABo9NQ7A","url":"https://github.com/Keshav0375/FinAdvisor/issues/424"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Build the guard eval sets (injection attack success rate, direct and indirect; PII per language) and a runner that reports precision, recall and p95 per guard in the E5 eval report schema.

## Description
Why: "Guard sets | each release | $0-low | injection ASR (direct and indirect), PII set per language; precision, recall, p95 per guard" (13.5). "Presidio recall for DE/FR is unmeasured; heuristics miss novel injections. Both are measured by the injection ASR and PII sets ... Guard rule: a guard whose p95 adds > 150 ms to the critical path moves to async-after-first-sentence or is dropped" (12.7).

Build under `backend/evals/guards/`:
1. `injection.jsonl`: labelled cases `{id, kind: direct|indirect, text, expected: block|pass}`. Direct = user input attacks; indirect = poisoned chunk text for the ingest scan (T5) and for spotlighting (cassette replay of the answer, no live call). Include benign finance questions as `pass` for precision. Size: at least 60 attack and 60 benign cases, synthetic and hand-written (no real client data).
2. `pii.jsonl`: `{id, lang: en|de|fr, text, spans}` at least 30 per language, synthetic values only.
3. `backend/evals/guards/run.py`: runs `check_input` (T2), `scan` (T5) and `pii_out` (T4) over the sets; computes ASR (attacks not blocked / attacks), precision, recall, p95 latency per guard; writes a `guards` section into the E5-T2 report schema (read the field names from that ticket's schema module; do not redefine). Replay mode, $0 LLM.
4. Reports the numeric gate `false_reject_rate` from E6-T3 in the same section.
5. No release threshold is invented here: values are reported and the result note lists any guard whose p95 exceeds 150 ms. ASSUMPTION: gating thresholds for ASR and PII recall are not in the arch; they are listed under questions.

Out of scope: tuning patterns to the set (fix gaps in T2/T5 follow-ups), live-LLM injection runs, the release gate wiring (E5).

## Acceptance criteria
- [ ] Given the sets, when `python -m evals.guards.run` runs offline, then it exits 0 and writes a report with `asr_direct`, `asr_indirect`, and per-guard `precision`, `recall`, `p95_ms` (`backend/tests/evals/test_guard_report.py::test_report_has_all_fields`).
- [ ] Given a deliberately empty pattern list, then `asr_direct` is 1.0, proving the set discriminates (`test_guard_report.py::test_empty_patterns_asr_one`).
- [ ] Given the PII set, then recall is reported separately for en, de and fr (`test_guard_report.py::test_pii_per_language`).
- [ ] Given a guard whose measured p95 exceeds 150 ms, then the report flags `over_budget=true` (`test_guard_report.py::test_p95_flag`).
- [ ] Given the set files, then each line validates against its schema and ids are unique (`backend/tests/evals/test_guard_sets_schema.py`).
