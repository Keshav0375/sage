---
key: "E2-T6"
title: "llm_gateway v0: frozen types and OpenAI adapter through Kong"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T2", "E2-T5"]
arch_refs: ["deep-dive/12-ai-system.md#121-components-and-interfaces", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057", "deep-dive/12-ai-system.md#1210-config-keys-v31-target", "deep-dive/12-ai-system.md#1213-done-checks", "deep-dive/06-interfaces-and-contracts.md#63-model-facing-contract-d1-d3-d37", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "decision-logs.md#adr-057-json-citation-contract-with-own-verifiers", "deep-dive/12-ai-system.md#1215-openai-token-limits-tiers-and-shed-ladder-d43-adr-060", "decision-logs.md#adr-060-control-openai-tokens-not-slots"]
issue: {"repo":"Keshav0375/FinAdvisor","number":375,"id":7043455513,"node_id":"I_kwDOSfd6OM8AAAABo9KaGQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/375"}
branch: "feat/E2-T6-llm-gateway-v0-interface-freeze"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/541"
updated: "2026-12-27"
---
## Summary
Create `backend/src/llm_gateway/` with the frozen request and event types, one OpenAI-compatible streaming adapter through Kong and an incremental parser for the strict JSON answer, and remove the `anthropic` package.

## Description
This is the interface freeze (D26) other work builds on. Every model call goes api -> Kong -> provider (12.1). The `kong/` service and the five `/llm/*` routes exist from E2-T5. Nothing calls the gateway yet; E2-T11 builds it at runtime. Read `docs/spikes/S-K1.md` (E2-T1: what passes through Kong, how `ai-proxy` treats `model`) and `docs/spikes/S-L1.md` (E2-T2) first: where they differ from the request below, the spikes win.

**Files (new), in `backend/src/llm_gateway/`:** `__init__.py`, `types.py`, `transport.py`, `openai_adapter.py`, `parser.py`, `gateway.py`, `prompts/static_policy_v1.md`; tests in `backend/tests/llm_gateway/`.

**`types.py` (Pydantic v2, frozen, `extra="forbid"`).** Field names are those of 12.1.
- `GatewayRequest`: `request_id`, `tenant_id`, `turn_id` (uuid; the budget and ledger key), `role` (`answer|degrade|aux|offline|embeddings`), `model`, `system`, `messages` (list of `{role: user|assistant, content}`), `passages` (at most 6), `question`, `as_of` (date), `max_completion_tokens` (default 1200), `response_schema` (default: the schema below), `stream` (always true), `prompt_version`. One more field, `jurisdiction: str`, ASSUMPTION: the user message of 12.4 needs it and 12.1 does not list it.
- `GatewayPassage`: `label` (`S1`..`S6`, unique), `chunk_id`, `doc_version`, `title` (may be empty), `section_path`, `text` (ASSUMPTION).
- `GatewayEvent`, a union with a `type` tag: `delta(text, sentence, citation_count)`, `citation(source, chunk_id, doc_version, quote, sentence)`, `refusal(reason)`, `degraded(reason)` (`reason` is `answer_model_unavailable` or `retrieval_only`; ASSUMPTION, arch 6.2 names no values), `usage(tokens_in, tokens_cached_in, cache_write_tokens, tokens_out, ratelimit_limit_tokens, ratelimit_remaining_tokens, ratelimit_reset_tokens)` (field names ASSUMPTION; `cache_write_tokens` is `usage.prompt_tokens_details.cache_write_tokens`, 0 when absent; the last three are the `x-ratelimit-limit-tokens`, `-remaining-tokens` and `-reset-tokens` response headers, ints and the raw reset string, `None` when absent; E2-T12 uses them), `error(code)`, `done(stop_reason)` (`stop_reason` is `stop`, `refusal`, `length` or `retrieval_only`; ASSUMPTION, E2-T11 sends it as `finish_reason`). `sentence` is a 0-based index (ASSUMPTION). `citation_count` is the number of `citation` events that follow for this sentence (ASSUMPTION), so a consumer can release a sentence without waiting for the next one. `error` ends the stream; no `done` follows it.

**Interface:** `LLMGateway.stream(request) -> AsyncIterator[GatewayEvent]`.

**`transport.py`** is the only code that sends HTTP to Kong (`httpx`, no `openai` SDK). `KongTransport(settings, http)`; `stream(role, body)` (async context manager yielding the `httpx.Response`, so the caller reads status and headers); `post_json(role, body, timeout_s) -> dict` (raises `httpx.HTTPStatusError`; E2-T8 and E2-T9 use it). URL `{KONG_LLM_BASE_URL}/{role}`; header `apikey: <KONG_LLM_API_KEY>` (ASSUMPTION: Kong `key-auth` default, set by E2-T5). Stream timeouts: `httpx` defaults (ASSUMPTION: no arch key).

**Request body (`openai_adapter.py`), exactly:**
```json
{"model": "<request.model>", "reasoning_effort": "none", "max_completion_tokens": 1200, "stream": true,
 "stream_options": {"include_usage": true}, "store": false,
 "prompt_cache_options": {"mode": "explicit"},
 "messages": [{"role": "system", "content": [{"type": "text", "text": "<request.system>",
     "prompt_cache_breakpoint": {"mode": "explicit"}}]}, "...history...",
   {"role": "user", "content": "<passages S1..S6><question> (as_of=YYYY-MM-DD, jurisdiction=<>, answer only from the sources)"}],
 "response_format": {"type": "json_schema", "json_schema": {"name": "cited_answer", "strict": true, "schema": {
  "type": "object", "additionalProperties": false, "required": ["sufficient", "sentences"],
  "properties": {"sufficient": {"type": "boolean"},
   "sentences": {"type": "array", "items": {"type": "object", "additionalProperties": false,
    "required": ["text", "citations"], "properties": {"text": {"type": "string"},
     "citations": {"type": "array", "items": {"type": "object", "additionalProperties": false,
      "required": ["source", "quote"], "properties": {
       "source": {"type": "string", "enum": ["S1", "S2", "S3", "S4", "S5", "S6"]},
       "quote": {"type": "string"}}}}}}}}}}}}
```
Arch 12.4 (D43): "The request sends `prompt_cache_options: {"mode": "explicit"}` and `prompt_cache_breakpoint` on the last content part of the static policy; rerank and aux calls send explicit mode with no breakpoint." So roles `answer` and `degrade` send the body above; roles `aux` and `offline` (ASSUMPTION for `offline`) send `prompt_cache_options` and a plain string system content, with no breakpoint.

`reasoning_effort` is `LLM_REASONING_EFFORT` (role `offline`: `OFFLINE_REASONING_EFFORT`). Each passage is rendered as `[S1] <title> | <section_path>` and its text on the next line (ASSUMPTION). `STATIC_POLICY` (the prompt file, `prompt_version` `static_policy_v1`, with a loader) carries: role, refusal policy, cite every claim with an exact quote, the `sufficient` rule, the demo disclaimer (informational only, no personalised advice), "<= 180 words".

**`parser.py`.** Feed it the content deltas. It needs `{"sufficient": <bool>, "sentences": [` first, then decodes one sentence object at a time (`json.JSONDecoder.raw_decode`; a decode error mid-stream means "wait for more"). No new dependency.
- A complete, schema-valid object emits one `delta`, then its `citation` events. Nothing is emitted from an incomplete object. `source` is mapped to the request's passage; a label with no passage gets no `citation` event.
- `sufficient=false`: `refusal INSUFFICIENT_CONTEXT`, no `delta`; drain the stream so `usage` still arrives, then `usage`, `done(stop_reason="refusal")`. A normal end is `done(stop_reason="stop")`.
- `finish_reason="length"`: drop the incomplete sentence, `done(stop_reason="length")`.
- Output that breaks the schema (wrong key order or type, extra or missing key, invalid JSON at the end with `finish_reason="stop"`): release nothing more, drain for `usage`, emit `usage`, `error MALFORMED_OUTPUT`. ASSUMPTION: arch says handling of malformed JSON is TBD.

**Retry (`gateway.py`).** SDK retries are off (no `openai` SDK; the `httpx` client keeps `retries=0`) and Kong retries are 0, so this is the only retry of a model stream. It applies to roles `answer` and `degrade` only, and only before the first content token: 429 retries once if `retry-after` is <= 1.5 s (missing or larger: no retry); 5xx or a transport error retries once after 300 ms; other 4xx never. A failed call ends with `error UNAVAILABLE` (ASSUMPTION). After the first token: no retry; a transport error, or a stream that ends without `finish_reason`, gives `error UPSTREAM_INTERRUPTED`.

**Config (`backend/src/config.py`).** Add `KONG_LLM_BASE_URL` (default `http://localhost:8000/llm`), `KONG_LLM_API_KEY` (required, checked like other secrets), `ANSWER_MODEL=gpt-6.1-terra`, `DEGRADE_MODEL=gpt-6-luna`, `AUX_MODEL=gpt-6-luna`, `OFFLINE_MODEL=gpt-6.2-sol`, `LLM_REASONING_EFFORT=none`, `OFFLINE_REASONING_EFFORT=low`, `ANSWER_MAX_COMPLETION_TOKENS=1200`. For `KONG_LLM_BASE_URL` only, the URL check accepts plain `http` only for `localhost`, `kong` (the Kong service name in compose and in `kind`) and an internal ALB DNS name (`internal-*.elb.amazonaws.com`; the demo uses `http://<internal ALB name>/llm`, 06 6.6); every other host needs `https`. `LIFECYCLE_TABLE` lists the three chat ids with no retirement date; the source URL becomes `https://platform.openai.com/docs/deprecations` (ASSUMPTION). `src/model_lifecycle.py` checks `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`.

**Remove. E2-T5 has already done the following, so do not redo it:** removed both `ANTHROPIC_*` keys from compose, `.env.example` and `.env.integration`; made `anthropic_api_key` optional; deleted the client in `main.py`; updated `test_lifespan.py`; dropped the key from the required and secret lists, the `test_service_gate.py` assert and the `compose` job teardown env; added `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, the four `*_MODEL` keys and other kong keys to `.env.example` (listed in `KONG_ONLY_KEYS` in `test_settings.py`) and `KONG_LLM_API_KEY=demo-kong-llm-key` to `.env.integration`. What is left:
- Remove `anthropic` from `backend/pyproject.toml`; regenerate `backend/poetry.lock` and the root `poetry.lock`.
- Remove `anthropic_api_key`, `anthropic_base_url`, `llm_model_answer|aux|judge|fallback`, `llm_fallback_enabled`, the `LLM_*` model lines in compose and `.env.example`, and the judge-differs-from-answer rule (ASSUMPTION: E5 adds its own judge key).
- `.github/workflows/ci-backend.yml` (split from `ci.yml` by E2-T3): in `backend-static`, `backend-unit` and `backend-integration`, replace the `ANTHROPIC_*` env with `KONG_LLM_API_KEY: ci-unused-kong-key`.
- `docker-compose.yml` `x-backend-env`: add `KONG_LLM_API_KEY: ${KONG_LLM_API_KEY:?}` (the same variable the `kong` service reads), `KONG_LLM_BASE_URL: http://kong:8000/llm`, and the four `*_MODEL` keys, the effort keys and `ANSWER_MAX_COMPLETION_TOKENS` as pass-through. Add the new keys that `.env.example` lacks. Remove every key that is now a Settings field from `KONG_ONLY_KEYS`.
- Update, replacing the removed keys and model ids, in `backend/tests/`: `conftest.py` (`TEST_ENV`, `live` comment), `test_settings.py` (add `KONG_LLM_API_KEY` to the required and secret keys; defaults, URL and boot-failure tests), `test_model_lifecycle.py` (inject retired rows with `monkeypatch.setitem`; CLI tests use an unknown id), `test_probes.py`, `test_entrypoint.py` (use the Langfuse rule as the model-level error), `test_no_hardcoded_models.py` (match `gpt-<n>` and `text-embedding-` ids), `docker/check_image.sh` (drop the removed import and key, and add `-e KONG_LLM_API_KEY=check-kong-key` to `migrate_env`, or `jobs migrate` fails boot).
- `.env.example`: `KONG_LLM_BASE_URL=http://localhost:8100/llm` (host run; Kong is on host port 8100; compose overrides it with `http://kong:8000/llm`).
- Remove the old vendor wording in `backend/pyproject.toml` (`live` marker), `README.md`, `CLAUDE.md`, `docs/ci.md`.

Out of scope: ledger and cost (E2-T7); the budget top-up before a retry (E2-T11 creates `llm_gateway/budget.py`); workflow, SSE and verifiers (E2-T11, E6); breaker, degrade, concurrency (E2-T12); `X-FA-*` headers and `traceparent` (E2-T15 adds them); embed and rerank clients (E2-T8, E2-T9). Live run with real OpenAI: E9-T1.

## Tests
- Unit: `backend/tests/llm_gateway/test_payload.py`, `test_types.py`, `test_parser.py`, `test_retry.py` (same folder), `backend/tests/test_import_boundary.py`, `backend/tests/test_settings.py`, `backend/tests/test_service_gate.py`
- Integration: `backend/tests/integration/test_llm_gateway_stub_kong.py`, `tests/compose/check_compose.sh`

## Acceptance criteria
- [ ] A capturing transport sees `POST {base}/answer` with the `apikey` header and a body equal to the one above, `sufficient` first (`backend/tests/llm_gateway/test_payload.py::test_request_body_exact`); the field names of `GatewayRequest` and each event equal the lists above; `max_completion_tokens` defaults to 1200 and 7 passages are rejected (`test_types.py::test_field_names_frozen`, `::test_limits`).
- [ ] `answer` and `degrade` bodies hold `prompt_cache_options` in explicit mode and exactly one `prompt_cache_breakpoint`, on the static policy; an `aux` body holds the mode and no breakpoint (`backend/tests/llm_gateway/test_payload.py::test_cache_breakpoint`).
- [ ] The `usage` event holds `cache_write_tokens` from the reply and the three token headers from the response; with the field and headers absent it holds 0 and `None` (`backend/tests/llm_gateway/test_parser.py::test_usage_event`); `GatewayRequest` requires `turn_id` (`test_types.py::test_field_names_frozen`).
- [ ] Each `delta.citation_count` equals the number of `citation` events that follow it with the same `sentence`, also 0 for a sentence with no usable label, and sentence 0's `delta` and `citation` events are emitted before any chunk of sentence 1 is fed (`test_parser.py::test_citation_count`).
- [ ] Only `config.py` and `llm_gateway/transport.py` under `backend/src/` use `kong_llm_base_url` (`backend/tests/test_import_boundary.py::test_only_transport_calls_kong`).
- [ ] With the answer split at every character offset, and SSE bytes split across network chunks, events are the same as for one chunk (`test_parser.py::test_split_chunks`).
- [ ] Cut-off JSON with `finish_reason="length"` emits only complete sentences; `sufficient=false` emits one `refusal`, no `delta`, and `usage` (`test_parser.py::test_cut_off`, `::test_sufficient_false`).
- [ ] For each schema break (extra key, `sentences` before `sufficient`, wrong type, broken JSON, plain text) no `delta` carries text from the bad part and the last event is `error MALFORMED_OUTPUT` (`test_parser.py::test_schema_break_releases_nothing`).
- [ ] 500 then 200 gives one retry after >= 300 ms; two 500s give `error`; 429 with `retry-after: 1` retries, with `5` does not; a role `aux` call that gets 500 is sent once; the client `KongTransport` uses has no transport retries; a drop after the first delta, or a stream with no `finish_reason`, gives `error UPSTREAM_INTERRUPTED` and one call (`backend/tests/llm_gateway/test_retry.py::test_retry_rules`, parametrised).
- [ ] Given a stub Kong on localhost (a real HTTP server in the test, no OpenAI) that streams a cited answer on `/llm/answer`, then `LLMGateway.stream` over a real `httpx` client gives `delta`, `citation`, `usage`, `done`, and the stub got the `apikey` header (`backend/tests/integration/test_llm_gateway_stub_kong.py::test_answer_stream`, marker `integration`; add its count to `ADDED_INTEGRATION`; `backend/tests/test_service_gate.py::test_integration_selection_lists_every_former_requires_db_test` passes).
- [ ] `git grep -niE 'anthropic|claude-' -- backend/src backend/pyproject.toml backend/poetry.lock poetry.lock .github docker-compose.yml .env.example .env.integration` prints nothing (that is the removal check); `poetry check --lock`, `python -m src.model_lifecycle`, `pytest` (unit and integration) and `tests/compose/check_compose.sh` pass.
- [ ] With no model env set, `Settings` holds `ANSWER_MODEL=gpt-6.1-terra`, `DEGRADE_MODEL=gpt-6-luna`, `AUX_MODEL=gpt-6-luna` and `OFFLINE_MODEL=gpt-6.2-sol`, and `.env.example` has the same values (`backend/tests/test_settings.py::test_model_id_defaults`).
- [ ] `.env.example` has `KONG_LLM_BASE_URL=http://localhost:8100/llm` (`backend/tests/test_settings.py::test_env_example_kong_url`).
- [ ] `KONG_LLM_BASE_URL` of `http://localhost:8100/llm`, `http://kong:8000/llm`, `http://internal-demo-123.us-east-1.elb.amazonaws.com/llm` and `https://example.com/llm` boot; `http://example.com/llm`, `http://demo-123.us-east-1.elb.amazonaws.com/llm` and `http://kong.example.com/llm` fail boot (`backend/tests/test_settings.py::test_kong_url_http_hosts`).
