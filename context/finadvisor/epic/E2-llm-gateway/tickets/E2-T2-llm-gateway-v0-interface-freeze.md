---
key: "E2-T2"
title: "llm_gateway v0: GatewayRequest/GatewayEvent, Anthropic adapter, 2 breakpoints"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E0-T13", "E2-T1"]
arch_refs: ["deep-dive/12-ai-system.md#121-components-and-interfaces", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-adr-044", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "deep-dive/12-ai-system.md#1210-config-keys-names-proposed-values-from-the-decision", "decision-logs.md#adr-043", "decision-logs.md#adr-044"]
issue: {"repo":"Keshav0375/FinAdvisor","number":375,"id":7043455513,"node_id":"I_kwDOSfd6OM8AAAABo9KaGQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/375"}
branch: null
pr: null
updated: "2026-12-20"
---
## Summary
Create the in-process `llm_gateway` package with the frozen `GatewayRequest`/`GatewayEvent` types and an Anthropic streaming adapter that sends exactly two `cache_control` breakpoints, `max_tokens` 600 and one pre-first-token retry.

## Description
Why: this is the interface freeze (D26) the other lanes build to. Add `backend/src/llm_gateway/` (`types.py`, `gateway.py`, `anthropic_adapter.py`, `config.py`, `prompts/static_policy_v1.md`) and make it the only caller of Anthropic. No orchestrator exists on master (the v2 `backend/src/agent/**` was deleted by E0-T16). `main.py` currently builds `anthropic.AsyncAnthropic` into `app.state.llm_client`; move that construction into `llm_gateway` (a factory the lifespan calls, using the kept `ANTHROPIC_API_KEY` and `ANTHROPIC_BASE_URL` settings) so `main.py` no longer imports `anthropic`, and update the kept `test_lifespan.py` to match. Tests go in new `backend/tests/llm_gateway/`. Pin `anthropic==2.21.0` (plan.md P4) in `pyproject.toml` and the lockfile. Pydantic v2 models.

Interface (12.1): `LLMGateway.stream(GatewayRequest) -> AsyncIterator[GatewayEvent]`.
- `GatewayRequest`: `request_id`, `tenant_id`, `model` (`ANSWER_MODEL` or `DEGRADE_MODEL`), `system` (STATIC_POLICY, breakpoint 1), `messages` (history, breakpoint 2), `search_results` (<= 6, source `fa://chunk/<id>@<version>`), `question`, `as_of`, `max_tokens` (600), `stream=true`, `prompt_version`. ASSUMPTION (from the arch): `request_id`, `tenant_id`, `prompt_version` are carried for ledger and traces.
- `GatewayEvent` union: `delta` (text), `citation` (source, block range, `cited_text`), `refusal` (reason), `degraded` (reason), `usage` (tokens in/out, cache read/write), `error` (code), `done` (stop reason). `usage` is a separate event so the ledger append needs no text.

Request shape (12.4): `system=[{type:text, text:<STATIC_POLICY>, cache_control:{type:ephemeral}}]`; <= 4 prior turns as text with `cache_control` on the last history block; then a user turn with `search_result` blocks (`citations:{enabled:true}`, volatile, uncached) and a text block `<question> (as_of=YYYY-MM-DD, jurisdiction=<>, answer only from the sources)`. No tools, no `thinking`, no `output_config.format` (citations plus structured output returns 400). Field names follow `docs/spikes/S-C1.md`; where it differs from 12.4, the spike wins.

Behaviour: sentinel `<<INSUFFICIENT_CONTEXT>>`: buffer the first 24 chars before releasing any `delta`; on a sentinel emit `refusal INSUFFICIENT_CONTEXT`, stop reading, bill no further output. Before the first token: 429 honours retry-after if <= 1.5 s; 529/5xx get one retry after 300 ms; then emit `error` (tier degrade is E2-T5). After the first token: no retry, emit `error UPSTREAM_INTERRUPTED`. Text cut off at `max_tokens` ends with `done` stop reason `max_tokens` (dropping that sentence is E2-T4). STATIC_POLICY carries: role, refusal policy, cite every claim, the sentinel rule, the standing disclaimer, "<= 180 words".

Config (12.10, pydantic-settings env): `ANSWER_MODEL=claude-sonnet-5-5`, `DEGRADE_MODEL=claude-haiku-5-5`, `ANSWER_MAX_TOKENS=600`.

Out of scope: cost meter and ledger (T3), workflow and SSE (T4), breaker, tiers, concurrency (T5), budget guard (T6), Bedrock (T7), Langfuse spans (T8), verifiers (E6).

## Acceptance criteria
- [ ] Given any built `GatewayRequest`, when the Anthropic payload is assembled, then it has exactly two `cache_control` markers and no `output_config` and no `thinking` key (`backend/tests/llm_gateway/test_payload.py::test_two_breakpoints_no_output_config`).
- [ ] Given a cassette of a cited stream (E0-T15 `replay` fixture, strict), when `stream()` runs, then events arrive as `delta`*, `citation`+, `usage`, `done` with source and `cited_text` set and 0 network calls (`test_stream_replay.py::test_cited_answer_events`).
- [ ] Given a cassette whose text starts with `<<INSUFFICIENT_CONTEXT>>`, when streamed, then exactly one `refusal INSUFFICIENT_CONTEXT` is emitted and no `delta` (`test_stream_replay.py::test_sentinel_refusal`).
- [ ] Given cassettes 529 then 200, when streamed, then one retry occurs after >= 300 ms and the answer completes; given 529 twice an `error` ends the stream; given a failure after the first delta, `error UPSTREAM_INTERRUPTED` and no retry (`test_retry.py::test_one_retry_before_first_token`, `::test_no_retry_mid_stream`).
- [ ] Given a `GatewayRequest` with `max_tokens` unset, then it is 600, and 7 `search_results` fail validation (`test_types.py::test_defaults_and_limits`).
- [ ] Given the repo, then `anthropic` is imported only under `backend/src/llm_gateway/` (`backend/tests/test_import_boundary.py::test_sdk_only_in_gateway`).
