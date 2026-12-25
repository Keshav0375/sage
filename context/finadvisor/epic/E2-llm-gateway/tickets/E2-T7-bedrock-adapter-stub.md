---
key: "E2-T7"
title: "Replace Bedrock stub: Ollama /llm/local, OLLAMA_ENABLED=false"
epic: "E2"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T2"]
arch_refs: ["deep-dive/12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057", "deep-dive/12-ai-system.md#1210-config-keys-v31-target", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "decision-logs.md#adr-055-models-openai-with-ollama-for-local-use"]
issue: {"repo":"Keshav0375/FinAdvisor","number":377,"id":7043457399,"node_id":"I_kwDOSfd6OM8AAAABo9Khdw","url":"https://github.com/Keshav0375/FinAdvisor/issues/377"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
The Bedrock stub is removed from the plan; let the gateway call a local Ollama model through Kong `/llm/local`, off by default.

## Description
Ollama is for local development and an exploratory eval arm only (ADR-055). It is not a production fallback and costs $0. Do not create any Bedrock code or flag (it is removed, D30).

What exists: E2-T2 made `backend/src/llm_gateway/` (role `local` is already in `GatewayRequest`, one OpenAI-compatible adapter, the JSON parser). E2-T10 made the Kong route `/llm/local`, rendered only when `OLLAMA_ENABLED=true`, with `OLLAMA_MODEL` and `OLLAMA_UPSTREAM_URL` (default `http://host.docker.internal:11434/v1/chat/completions`, Ollama on the developer's Mac); its env keys are already in the `kong` service and `.env.example`. See the Ollama `upstream_url` row in `docs/spikes/S-K1.md` (E2-T9). E2-T3 records role `local` as provider `ollama`, cost 0.

**Build:**
- `backend/src/config.py` (change): `OLLAMA_ENABLED` (default false) and `OLLAMA_MODEL` (unset; blank reads as unset; example `qwen3:8b`). `OLLAMA_ENABLED=true` without a model fails boot.
- `docker-compose.yml` `x-backend-env` (change): pass `OLLAMA_ENABLED` and `OLLAMA_MODEL` to the api, the same variables the kong service reads, so they cannot differ. `backend/tests/test_settings.py` (change): remove both from `KONG_ONLY_KEYS`.
- `backend/src/llm_gateway/gateway.py` and `openai_adapter.py` (change): role `local` uses the same adapter, schema and parser. The body omits `reasoning_effort` (the key applies to answer, degrade and aux) and `store` (ASSUMPTION). The caller sets `model = settings.ollama_model`. With `OLLAMA_ENABLED=false`, `stream()` for role `local` yields `error LOCAL_DISABLED` (ASSUMPTION) and sends no HTTP. No tier degrade from or to `local`.
- Ollama's strict-schema adherence is UNCONFIRMED. Output that does not match releases no unverified text (`error MALFORMED_OUTPUT`, E2-T2). `max_completion_tokens` support is also UNCONFIRMED; if the live run shows it is ignored, record that in the README.
- `README.md` (change): how to run it: `ollama pull <model>`, set both variables, restart `kong` and `api`.

**Live test** `backend/tests/llm_gateway/test_local_live.py` (new), marked `live` and not `integration`: `tests/conftest.py` deselects it unless `LIVE_API_TESTS=1`, so CI never runs it and `scripts/check_no_skips.sh` sees no skip. It reads `KONG_LLM_BASE_URL` (host side: `http://localhost:<KONG_LLM_HOST_PORT>/llm`, default port 8100), `KONG_LLM_API_KEY` and `OLLAMA_MODEL` from the environment at import time (the autouse fixture clears Settings keys during tests), and calls `pytest.skip` when any is unset, or Kong or the route or Ollama does not answer. Use a fake ledger.

Out of scope: running Ollama in compose or AWS, a judge or eval arm on Ollama (E5), any fallback to it.

## Acceptance criteria
- [ ] With default config, role `local` yields only `error LOCAL_DISABLED` and the capturing transport saw no request (`backend/tests/llm_gateway/test_local.py::test_disabled_by_default`).
- [ ] With the flag on, the request goes to `{base}/local` with the configured tag and the same `response_format` as `answer`, without `reasoning_effort`; a valid streamed reply gives `delta` and `citation` events, plain text gives `error MALFORMED_OUTPUT` (`test_local.py::test_same_contract`).
- [ ] `OLLAMA_ENABLED=true` with no `OLLAMA_MODEL` fails boot and names the variable (`backend/tests/test_settings.py::test_ollama_needs_model`).
- [ ] `LIVE_API_TESTS=1 poetry run pytest tests/llm_gateway/test_local_live.py` passes or skips with the reason when Ollama is absent; without `LIVE_API_TESTS` the test is deselected; `tests/compose/check_compose.sh` passes with the flag off.
