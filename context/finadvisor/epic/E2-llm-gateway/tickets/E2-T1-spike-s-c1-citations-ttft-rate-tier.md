---
key: "E2-T1"
title: "Spike S-C1: search_result spec, Haiku/Sonnet 5.5 citations, TTFT, rate tier"
epic: "E2"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: []
arch_refs: ["deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-adr-044", "deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "decision-logs.md#adr-043", "decision-logs.md#adr-044"]
issue: {"repo":"Keshav0375/FinAdvisor","number":374,"id":7043454572,"node_id":"I_kwDOSfd6OM8AAAABo9KWbA","url":"https://github.com/Keshav0375/FinAdvisor/issues/374"}
branch: null
pr: null
updated: "2026-12-20"
---
## Summary
Measure, against the real Anthropic API, whether `search_result` citations work on Sonnet 5.5 and Haiku 5.5, what first-token latency and rate tier a new key gets, and what a cache write costs, and record the result and the fallback.

## Description
Why: several arch values are UNCONFIRMED and block the gateway freeze (E2-T2): "`search_result` field names and limits are UNCONFIRMED until spike S-C1 reads the spec" (12.4); "Haiku 5.5 support for `search_result` citations is UNCONFIRMED (spike S-C1)" (12.3); "Anthropic usage tier for a new key may cap near 50 RPM (UNCONFIRMED)" (12.3); prompt-cache "write multiplier UNCONFIRMED" (12.6); Sonnet 5.5 TTFT budget 700 / 1800 ms p50 / p95 is UNCONFIRMED (12.2 stage 10). ADR-044 trigger: "Spike S-C1 shows Citations unsupported on a model."

Build (script only, no product code; create `backend/scripts/spikes/`, `docs/spikes/` and `backend/tests/scripts/`, all absent after E0-T16): `backend/scripts/spikes/s_c1.py` using the pinned `anthropic` 2.21.0 SDK (plan.md P4) that:
1. Sends the 12.4 request shape (6 `search_result` blocks with `source` `fa://chunk/<id>@<version>`, `title`, `content:[{type:text}]`, `citations:{enabled:true}`; `max_tokens=600`, `stream=true`, no `output_config.format`, no `thinking`) to `claude-sonnet-5-5` and `claude-haiku-5-5`, N >= 20 calls each. Records: whether `citations_delta` of type `search_result_location` arrives, its field names (source, block range, `cited_text`), the documented `search_result` limits, and whether the `<<INSUFFICIENT_CONTEXT>>` sentinel appears when sources do not answer.
2. Measures time to first text delta (p50, p95 ms).
3. Reads `anthropic-ratelimit-*` headers and states the RPM and TPM of the key's tier.
4. Sends the same system prompt twice inside 5 min with breakpoint 1 and reads `usage.cache_creation_input_tokens` / `cache_read_input_tokens` to derive the write multiplier and confirm the 512-token minimum.
5. Checks whether thinking tokens are billed with no `thinking` parameter (usage output tokens vs streamed text).

Needs `ANTHROPIC_API_KEY`; this is the one ticket that makes live calls, run by hand, never in CI. The script aborts at USD 1 estimated spend.

Pass thresholds (written in the result file before the numbers): citations present on 100% of grounded answers for each model; Sonnet 5.5 TTFT p50 <= 1.0 s and p95 <= 1.8 s (arch budget 700 / 1800 ms); rate tier >= 50 RPM; write multiplier recorded (no threshold).
Fallbacks on fail: Haiku has no citations -> the degrade tier answers from the same prompt without native citations and the verifier marks `verification: partial` (12.3); field names differ -> D3 stays, fields adjusted in code (plan.md section 7); tier too low for `LLM_MAX_INFLIGHT=8` -> lower `LLM_MAX_INFLIGHT` and record it; citations unsupported on Sonnet -> ADR-044 revisit, stop and report to the boss.

Out of scope: any gateway code (E2-T2), Voyage latency (spike S-V1), CloudFront SSE (S-A1).

## Acceptance criteria
- [ ] Given a key, when `python backend/scripts/spikes/s_c1.py --n 20` finishes, then `docs/spikes/S-C1.md` exists with, for both models, measured citation presence, field names, TTFT p50 and p95, rate-tier RPM/TPM and cache write multiplier, and the pass thresholds above the numbers (check: `grep -c "PASS\|FAIL" docs/spikes/S-C1.md` >= 4).
- [ ] Given the result, when a threshold fails, then the file names which fallback from this ticket applies; when all pass it says "no fallback" (check: file has a `## Fallback` section).
- [ ] Given the result file, then `arch/decision-logs.md` ADR-043 or ADR-044 carries a line `Addendum S-C1 (<date>): <outcome>` and 12.4 no longer says UNCONFIRMED for the confirmed fields (check: `grep "Addendum S-C1" decision-logs.md` exits 0).
- [ ] Given a recorded citations stream via the `replay` fixture, when `parse_stream()` of the script runs, then it prints the same table with 0 live calls (`backend/tests/scripts/test_s_c1_parse.py::test_parses_recorded_stream`).
- [ ] Given a run whose estimated spend passes USD 1, then the script aborts non-zero (`test_s_c1_parse.py::test_budget_abort`).
