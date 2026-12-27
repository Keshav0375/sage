---
key: "E6"
title: "Safety: verifiers, guards and safety eval sets"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0"]
arch_refs: ["deep-dive/12-ai-system.md#125-verifiers-bound-to-model-written-quotes", "deep-dive/12-ai-system.md#127-guardrails-d6-adr-045", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057", "deep-dive/08-security-and-privacy.md#81-owasp-llm-top-10-2025-mapping", "deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate", "deep-dive/08-security-and-privacy.md#88-role-policy-and-licence-footers", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "decision-logs.md#adr-045-guardrails-on-aws", "decision-logs.md#adr-057-json-citation-contract-with-own-verifiers", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery"]
issue: {"repo":"Keshav0375/FinAdvisor","number":359,"id":7043432534,"node_id":"I_kwDOSfd6OM8AAAABo9JAVg","url":"https://github.com/Keshav0375/FinAdvisor/issues/359"}
updated: "2026-12-26"
---
## Goal
Lane L-SAFE: all guards run in-app, with no vendor guardrail service. Query time: input guard (size cap, Presidio pseudonymize fail closed, injection heuristics, spotlighting of passages `S1`..`S6`, disclaimer), citation verifier bound to the `source` label and the model-written `quote`, numeric gate, sentence-buffered PII-out scan. Ingest time: scan and quarantine before indexing. Plus the injection ASR and PII eval sets, the refusal and role policy with licence footers, and the OWASP LLM Top 10 map as a test. Nothing is dropped silently: a failed sentence is counted (`verifier_fail`) and never emitted.

## Scope
Tickets (see plan.md section 3):
- E6-T1 citation verifier bound to source labels and quotes (slice 1); `refetch_cited_chunks` moves with the cache module (v3.2)
- E6-T2 input guard: Presidio (in a process pool, off the event loop), injection heuristics, spotlighting, disclaimer (slice 1)
- E6-T3 numeric gate
- E6-T4 sentence-buffered PII-out scan
- E6-T5 ingest scan into quarantine
- E6-T6 injection ASR and PII eval sets
- E6-T7 refusal policy, role policy and licence footers, OWASP LLM map test

Out of scope: gateway, SSE mapper and sentence buffering (E2), retrieval and confidence gate (E1), quarantine table and Pandera validation (E4-T8), eval runner and release gate (E5), Kong config (E2, E7), any content check in Kong (`ai-prompt-guard` is not adopted, ADR-045), any per-request classifier call.

## ADRs
ADR-044 (answer contract, verifiers), ADR-045 (guardrails on AWS), ADR-057 (model-written quotes).

## Exit criteria
From 12.13 and 8.11, the parts this lane owns:
- Unit tests: invented source label rejected; quote not in chunk rejected; number not in quote rejected.
- Presidio error on input returns `GUARD_ERROR` (fail closed); injection heuristic hit returns refusal `POLICY` at $0 LLM.
- Injection ASR and PII sets reported with precision, recall and p95 per guard; no guard adds more than 150 ms p95 to the critical path, else it moves async or is dropped.
- OWASP LLM01-LLM10 map has a test per row that names its control.

## Re-plan 2026-12-20 (pruned master)
- Changed: E6-T7 only (footer wording is written fresh, endpoint list comes from merged E1-E4 code or arch 06, since `docs/adr` and the v2 router are deleted). No ticket grew; sizes unchanged. E6-T1..T6 build new `guard_in`, `guard_out`, `ingest` modules and are unchanged.
