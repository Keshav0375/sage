---
key: "E8-T1"
title: "Spike S-O1: OTLP with SigV4 to X-Ray from Python"
type: "spike"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: []
arch_refs: ["deep-dive/09-observability.md#91-tracing", "deep-dive/10-open-questions.md#101-phase-0-spikes", "decision-logs.md#adr-051-observability-and-spend-control-on-aws"]
issue: {"repo":"Keshav0375/FinAdvisor","number":426,"id":7043504390,"node_id":"I_kwDOSfd6OM8AAAABo9NZBg","url":"https://github.com/Keshav0375/FinAdvisor/issues/426"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Measure whether the Python OTel SDK can export spans to the X-Ray OTLP endpoint with SigV4 signing, and record the result and the fallback in an ADR addendum.

## Description
Why: "requires X-Ray Transaction Search, which the `bootstrap` stack enables in both accounts; the ADOT X-Ray exporter is deprecated; Python SigV4 exporter UNCONFIRMED (spike S-O1, open); last fallback logs-only" (9.1). Open-questions row: "S-O1 | Python OTLP/SigV4 exporter to X-Ray | D24 | ADOT sidecar, then logs-only". So the target is OTLP/HTTP to `https://xray.us-east-1.amazonaws.com/v1/traces`.

Time box: half a day. Work in `spikes/s-o1/` (throwaway, not imported by `backend/`):
1. Enable Transaction Search in a sandbox account, send 10 spans with the OTel Python SDK `OTLPSpanExporter` (HTTP/protobuf) with SigV4 (botocore `SigV4Auth` on each request, via a session or custom `requests` auth), using task-role style credentials.
2. Check each span is visible in X-Ray with its name, attributes and parent link, and the trace id matches the one set on the log line.
3. Measure the added latency of `BatchSpanProcessor` export on the request path (must be async), and whether credentials refresh works across one token expiry.
4. If SigV4 export fails, try the ADOT collector sidecar (OTLP in, SigV4 to X-Ray); record the memory it adds (the sidecar goes in the `api` and `worker` task definitions, 9.1). If that fails, record logs-only.

Out of scope: production tracing code (E8-T2), Terraform for the sidecar.

## Tests
- Unit: none. The spike is throwaway code in `spikes/s-o1/`, and `backend/` does not import it.
- Integration: none. The spike only measures the X-Ray endpoint of a sandbox account. E8-T2 tests the production code.

## Acceptance criteria
- [ ] Given the spike script run against a sandbox account, when 10 spans with parent links are exported, then all 10 appear in X-Ray with names and attributes, recorded in `library/research/r5/s-o1-result.md` with screenshots or CLI output.
- [ ] Given the result, then the note `library/research/r5/s-o1-result.md` states the chosen path (direct SigV4, ADOT sidecar, or logs-only) and the measured export overhead in ms at p95 and sidecar memory if used.
- [ ] Given the result, then `decision-logs.md` ADR-051 has an addendum with the measured numbers and, if direct SigV4 failed, the fallback chosen (`rg "S-O1 addendum" arch/decision-logs.md` returns it).
- [ ] Given the spike code, then it holds no AWS credentials and `spikes/s-o1/` is not imported from `backend/` (`rg "s-o1" backend/` returns nothing).
