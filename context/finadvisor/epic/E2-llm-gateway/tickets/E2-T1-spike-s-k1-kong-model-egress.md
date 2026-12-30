---
key: "E2-T1"
title: "Spike S-K1: Kong 3.9.5 model egress without a licence"
type: "spike"
epic: "E2"
repo: "FinAdvisor"
size: "S"
status: "done"
depends_on: []
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/10-open-questions.md#101-phase-0-spikes", "deep-dive/12-ai-system.md#1214-open-unconfirmed-kept-for-architecture-section-6", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057", "deep-dive/12-ai-system.md#1215-openai-token-limits-tiers-and-shed-ladder-d43-adr-060"]
issue: {"repo":"Keshav0375/FinAdvisor","number":473,"id":7280023672,"node_id":"I_kwDOSfd6OM8AAAABsexYeA","url":"https://github.com/Keshav0375/FinAdvisor/issues/473"}
branch: "spike/E2-T1-spike-s-k1-kong-model-egress"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/535"
updated: "2026-12-27"
---
## Summary
Prove with a stub OpenAI upstream that Kong OSS 3.9.5 can carry every model call, and record each answer and its fallback.

## Description
All model calls will go from the app through Kong routes `/llm/*` to OpenAI. Arch 6.5: "`ai-proxy` in 3.9 fixes one model per plugin and has no embeddings route type (`llm/v1/embeddings` needs 3.11), so each route has one model, and embeddings use `preserve` (UNCONFIRMED; fallback: a plain Kong service with `request-transformer` that adds the key)". The behaviour was read from Kong source at 3.9.1 and never run on 3.9.5. This ticket is the model part of spike S-K1. The edge part (browser routes, edge SSE, edge plugins) was removed, because Kong has no edge routes.

No product code. No OpenAI key is needed: a stub plays OpenAI. Image: `kong:3.9.5`, DB-less, no licence. If that tag cannot be pulled, stop and report.

Create:
- `backend/scripts/spikes/s_k1/stub_openai.py` (new): stdlib HTTP server. Serves `/v1/chat/completions` (SSE with a 500 ms gap between chunks; a last chunk with `usage`) and `/v1/embeddings`; returns `x-ratelimit-limit-*`, `x-ratelimit-remaining-*` and `x-ratelimit-reset-*` headers for both `requests` and `tokens`; puts `usage.prompt_tokens_details.cache_write_tokens` (a non-zero number) in the streamed and the non-streamed reply; records each request's path, headers and body for the checks.
- `backend/scripts/spikes/s_k1/kong.yml` (new): DB-less config with one chat route and one embeddings route.
- `backend/scripts/spikes/s_k1/plugins/kong/plugins/s-k1-hello/handler.lua` and `schema.lua` (new): a hello-world plugin that reads the `usage` object in `body_filter` and writes the token counts to the Kong log.
- `backend/scripts/spikes/s_k1/run.sh` (new): starts Kong and the stub with docker, runs one check per row below, prints PASS or FAIL per row, removes the containers on exit.
- `docs/spikes/S-K1.md` (new): the note. One section `## Model egress`.

Arch 12.4: "E2-T1 must prove that Kong passes these fields" (prompt cache fields, `cache_write_tokens`).

Each question must have a row in the note: `| question | command or check | result | fallback |`.

| Question | Check in `run.sh` | Fallback if it fails |
|---|---|---|
| `ai-proxy` chat SSE is not buffered | client receives the first chunk before the stub sends the last one | TBD (report to the boss) |
| `response_format` passes through | stub-recorded body holds the field unchanged | TBD (report to the boss) |
| `reasoning_effort` passes through | same | TBD (report to the boss) |
| `stream_options` passes through, and the `usage` chunk comes back | same, plus client sees `usage` | TBD (report to the boss) |
| `store: false` passes through | same | TBD (report to the boss) |
| `route_type: preserve` with `upstream_path: /v1/embeddings` works | stub gets the embeddings body unchanged, with the key added by Kong | plain Kong service + `request-transformer` that adds the key |
| `ai-proxy` body size default | POST growing bodies (up to over 1 MB) with no setting, then with `max_request_body_size` 1 MB and a 1 MB body buffer; record the default | set 1 MB (arch ASSUMPTION); if 1 MB still fails, TBD |
| The custom plugin loads (`KONG_PLUGINS=bundled,s-k1-hello`) and reads `usage` from a stream in `body_filter` | Kong log holds the stub's token counts | TBD (report to the boss) |
| `x-ratelimit-*` response headers (requests and tokens) come back to the caller | client sees all six stub headers | the shed ladder runs on 429 and `retry-after` only (arch 12.15) |
| `prompt_cache_options` and `prompt_cache_breakpoint` pass through | stub-recorded body holds `prompt_cache_options: {"mode": "explicit"}` and, on the last content part of the system message, `prompt_cache_breakpoint: {"mode": "explicit"}`, both unchanged | TBD (report to the boss) |
| `cache_write_tokens` comes back in `usage` | client sees `usage.prompt_tokens_details.cache_write_tokens` with the stub's value, streamed and non-streamed | TBD (report to the boss) |
| `upstream_url` (the `OPENAI_UPSTREAM_URL` test stub) redirects the `openai` provider, chat and `preserve` | stub receives both | TBD (report to the boss) |
| The provider auth header can come from an env vault reference (`{vault://env/...}` holding `Bearer <key>`) | stub sees the header; the rendered file holds no key | TBD (report to the boss) |
| What `ai-proxy` does when the body's `model` is absent or differs, per route type | record status and body | record only |

The note ends with `## ADR-054 addendum` holding the text to paste into the decision log of the sage repo: `Addendum S-K1 (<date>): <one line per failed or changed item, or "model egress confirmed">`. A FAIL whose fallback is TBD: finish the other rows, then report to the boss.

Out of scope: `kong/` product files (E2-T5), the Langfuse plugin (E2-T15), trace export.

## Tests
- Unit: `backend/tests/spikes/test_spike_result_files.py`
- Integration: `backend/scripts/spikes/s_k1/run.sh` (the spike checks; docker and the stub; run by hand, not a CI job)

## Acceptance criteria
- [ ] Given docker and no OpenAI key, when `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh` runs, then it prints one PASS or FAIL per table row (14 rows), leaves no container, and exits non-zero only if a check could not run.
- [ ] Given the note, then `## Model egress` has all 14 rows with a result (PASS, FAIL or a recorded value) and a fallback cell, and `## ADR-054 addendum` exists (`backend/tests/spikes/test_spike_result_files.py::test_s_k1_has_every_row`, added by this ticket).
- [ ] Given a FAIL row, then its fallback is the one above and the addendum names it (same test).
- [ ] Given `run.sh`, then the rows for the six `x-ratelimit-*` headers, the two prompt cache fields and `cache_write_tokens` each print their own PASS or FAIL, and a missing header or field prints FAIL (same `run.sh`; `test_s_k1_has_every_row` requires these three rows by name).
- [ ] `cd backend && poetry run ruff check . && poetry run pytest tests/spikes` passes.
