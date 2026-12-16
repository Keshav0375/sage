---
key: "E15-T7"
title: "Bedrock adapter stub behind BEDROCK_ENABLED, default off"
epic: "E15"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E15-T2"]
arch_refs: ["deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "deep-dive/12-ai-system.md#121-components-and-interfaces", "deep-dive/12-ai-system.md#1210-config-keys-names-proposed-values-from-the-decision", "decision-logs.md#adr-043"]
issue: {"repo":"Keshav0375/FinAdvisor","number":377,"id":7043457399,"node_id":"I_kwDOSfd6OM8AAAABo9Khdw","url":"https://github.com/Keshav0375/FinAdvisor/issues/377"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Add a Bedrock adapter that implements the gateway adapter interface but raises a clear not-enabled error, selectable only by the `BEDROCK_ENABLED` flag, default false.

## Description
Why: "Bedrock adapter is a stub behind the same `LLMGateway` interface, flag `BEDROCK_ENABLED=false`. Live Bedrock route rejected: needs a cross-Region profile, likely blocked on the free plan" (12.3, ADR-043). The stub keeps the adapter seam honest (explicit `cache_control` keeps the route possible, 12.6) without a live path.

Build `backend/src/llm_gateway/bedrock_adapter.py` with the same `stream(GatewayRequest)` signature as the Anthropic adapter (T2 defines the adapter protocol; if T2 has no explicit protocol class, add `adapters.py` with one). Adapter selection in `gateway.py` by config: `BEDROCK_ENABLED=false` (default) always the Anthropic adapter. With the flag true, the stub yields one `error` event code `BEDROCK_NOT_IMPLEMENTED` and `done`. No `boto3` bedrock-runtime import at module load, no network call, no model id mapping. The flag appears in `.env.example` and in the config doc 12.10 list.

Out of scope: any real Bedrock call, cross-Region profile, Guardrails (12.7 says not used on the hot path), fallback routing from Anthropic to Bedrock.

## Acceptance criteria
- [ ] Given default config, when the gateway is built, then the selected adapter is the Anthropic one (`backend/tests/llm_gateway/test_adapter_select.py::test_default_is_anthropic`).
- [ ] Given `BEDROCK_ENABLED=true`, when `stream()` runs, then it yields exactly `error BEDROCK_NOT_IMPLEMENTED` then `done` and makes no network call (`test_adapter_select.py::test_bedrock_stub_errors`, run with sockets blocked).
- [ ] Given the Bedrock adapter class, then it satisfies the same adapter protocol as the Anthropic adapter (`test_adapter_select.py::test_protocol_conformance`).
- [ ] Given `python -c "import llm_gateway.gateway"` in an env without `boto3`, then it imports (`test_adapter_select.py::test_no_boto_at_import`).
