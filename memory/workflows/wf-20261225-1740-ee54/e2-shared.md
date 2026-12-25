# Shared names and decisions for the E2 ticket writers (coordinator, 2026-12-25)

Binding so that tickets written in parallel agree. arch/ wins over this file. Mark names that arch does not give as ASSUMPTION in the ticket.

## Sizes and depends_on (exact)
T9 S [] | T10 M ["E2-T9"] | T1 M ["E2-T10"] | T2 M ["E2-T1"] | T3 S ["E2-T2"] | T11 M ["E2-T3"] | T12 M ["E2-T11"] | T8 M ["E2-T10","E2-T3"] | T7 S ["E2-T2"] | T4 M ["E2-T2","E2-T12"] | T5 M ["E2-T2"] | T6 S ["E2-T3","E2-T11","E2-T12"]
Build order: T9, T10, T1, T2, T3, T11, T12, T8, T7, T4, T5, T6. master must be green after each.

## Kong (T9, T10, T8, T7)
- Spike (T9): `backend/scripts/spikes/s_k1/` (stub OpenAI upstream, spike kong config, hello-world plugin, run script); note `docs/spikes/S-K1.md` (E7-T2 later adds the edge part to the same note). ADR-054 addendum text is written inside the note (arch/ lives in the sage repo, not in FinAdvisor).
- Product: `kong/Dockerfile` (`kong:3.9.5` pinned by digest, `USER kong` because CI trivy scans it), `kong/kong.yml.tmpl`, `kong/entrypoint.sh` (renders the config). Kong tests in `tests/kong/`: `stub_openai.py`, render test, runtime check script. CI job `kong-config` (`kong config parse` on every rendered variant).
- Compose service `kong`, proxy port 8000 inside the network; api uses `http://kong:8000/llm`; host publish on loopback via `KONG_LLM_HOST_PORT` (check the api's host port in compose so they do not clash).
- Kong env: `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, `KONG_OFFLINE_ROUTE_ENABLED`, `OLLAMA_ENABLED`, `OLLAMA_MODEL`, `OLLAMA_UPSTREAM_URL` (arch 12.10); ASSUMPTION additions: `OPENAI_UPSTREAM_URL` (test stub override, unset otherwise, never set in AWS), `KONG_LLM_ALLOW_CIDRS` (ip-restriction list; lets a test get a 403), `KONG_LLM_RATE_LIMIT_PER_MINUTE` (value TBD in arch: the `.env.example` value is a placeholder; E2-T1 sets it after S-L1 shows the rate tier). Route models are rendered from `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`, `EMBED_MODEL` so api and Kong cannot differ.
- Consumer key header: `apikey` (Kong key-auth default; arch says TBD; ASSUMPTION), `hide_credentials: true`. T10 fixes it, T2 sends it.
- `langfuse-tracer` in `kong/plugins/langfuse-tracer/` is added by T8, not T10. Edge routes `/v1/*`, health and `X-FA-*` stripping of edge traffic are E7-T15.
- `X-FA-Request-Id`, `X-FA-Prompt-Version`, `X-FA-Tenant-Hash`, `traceparent`: T8 adds them in the gateway in the same PR as the plugin that removes them, so the provider never receives them at any commit. T2 only carries the fields in `GatewayRequest`.

## Gateway code (T2, T3, T11, T12, T7, T4, T5, T6)
- `backend/src/llm_gateway/`: `types.py`, `gateway.py` (`LLMGateway.stream`), `transport.py`, `openai_adapter.py`, `parser.py`, `prompts/static_policy_v1.md` (T2); `prices.py`, `meter.py` (T3); `breaker.py` (T5); `budget.py`, `ledger_export.py` (T6). Settings stay in `backend/src/config.py` (merged pattern).
- `transport.py` (T2 creates): the only place that sends HTTP to Kong. `KongTransport.stream(role, body)` and `KongTransport.post_json(role, body, timeout_s)`; URL = `{KONG_LLM_BASE_URL}/{role}`, roles answer, degrade, aux, offline, local, embeddings; sends `apikey`; `httpx` (no `openai` SDK). T3 adds the `llm_ledger` append inside both, from the response `usage`; T11 (`embeddings`) and T12 (`aux`) call `post_json`, so their spend is recorded without extra code.
- Events: T2 emits, per complete sentence object, one `delta` (the sentence text) and then that sentence's `citation` events; both carry a `sentence` index (ASSUMPTION). `usage` fields: tokens in, cached in, out. Verifiers are E6; T4 holds the hook before SSE.
- Settings T2 adds: `KONG_LLM_BASE_URL`, `KONG_LLM_API_KEY` (required, so missing fails boot), model and effort keys of 12.10. The URL validator `_url_safe` today rejects `http://kong:8000`; T2 must allow host `kong` for this field. Every new required key needs: CI env, `backend/tests/conftest.py` `TEST_ENV`, `.env.example`, `.env.integration` (no value starting `sk-` or `pa-`), compose.
- `backend/tests/test_settings.py` requires every `.env.example` key to be a Settings field or `*_HOST_PORT`: T10 must give it an explicit set of kong-container keys.
- Model lifecycle check (`S/model_lifecycle.py`, ADR R6 line ~819 of decision-logs.md) stays: T2 replaces the table ids with the configured OpenAI ids, no retirement date invented. Ollama tags are not checked.
- Anthropic removal split: T10 removes `ANTHROPIC_*` from compose and `.env.example`, deletes the unused client built in `main.py` lifespan, and makes `anthropic_api_key` optional (so boot and compose stay green); T2 removes the package (backend and root `poetry.lock`), the settings, CI env, test env and docs mentions.
- Tests: `backend/tests/llm_gateway/`; cassettes `backend/tests/fixtures/cassettes/openai_*.json` (replay matches method + URL only, so assert request bodies with a capturing transport). Test base URL `http://localhost:8000/llm`. CI makes no live call; no OpenAI key in CI.
- Live tests: use the `live` marker and check how CI deselects it (`check_no_skips.sh` fails skips in the integration job).
- T11 owns migration `backend/migrations/versions/0006_openai_embed_generation.py` (register generation 2 `text-embedding-3-small` dim 1024, its own partial HNSW index, move the active pointer; never edit 0002). Check `generations.py` and arch 05-1 5.14 and bump the `0005` head pins (code map section 6). No product code writes chunks yet, so say so: no real local vectors to re-embed; gen 1 rows stay and are invisible; E4 ingest embeds into the active generation.
- T12: the rerank client returns `score / 100` (ASSUMPTION), so `rerank_score`, the gate code and the passage schema keep their scale. Demo set and thresholds stay `demo`; real fit is E5-T10.
- T6 ledger row format (E5-T11 reuses it): one JSON object per line with the `llm_ledger` columns `id, ts, provider, model, tokens_in, tokens_out, cost_usd, request_id`. Module `backend/src/llm_gateway/ledger_export.py`, run as `python -m src.llm_gateway.ledger_export` (verify the module prefix on master; imports there are `src.*`).

## Spikes (T1)
`backend/scripts/spikes/s_l1.py`, `s_e1.py`; tests `backend/tests/spikes/test_s_l1_script.py`, `test_s_e1_script.py`; notes `docs/spikes/S-L1.md`, `docs/spikes/S-E1.md` with the addendum text for ADR-057 / ADR-056. T1 runs before the gateway exists, so it calls Kong with `httpx`. Without an OpenAI key it runs against the stub and marks every live number UNVERIFIED.

## Writing rules
- Format: skill `boss:layout`. Keep `key`, `issue`, `branch`, `pr`, `status`, file name; `updated: "2026-12-25"`; new tickets `issue: null`, `branch: null`, `pr: null`, `status: "todo"`.
- A developer builds from the ticket alone: state files to create (mark `(new)`), change, delete, with callers and tests; contracts; config keys; fallbacks. About 100 lines at most.
- Every path that is changed or deleted exists on origin/master (check with `git -C /Users/keshav/Projects/FinAdvisor ls-tree -r --name-only origin/master`) or is marked new (or is created by an earlier E2 ticket, and says which).
- Every acceptance criterion can fail and names a test path or command. No AWS, no dependency outside E0, E1, E2 (a later ticket may be named as owner of something left out).
- `voyage|anthropic|claude|sonnet|haiku|opus|cache_control|bedrock|rerank-3|search_result|INSUFFICIENT_CONTEXT>>|S-C1|S-V1` (case-insensitive) may appear only on a line that itself says it removes, deletes or replaces that item, or inside a fixed file name.
- `arch_refs`: `deep-dive/<file>.md#<slug>` or `decision-logs.md#adr-0NN`; use the current heading slug (GitHub rules) or an explicit `<a id>`.
- No invented numbers. Keep UNCONFIRMED, ESTIMATE, ASSUMPTION, TBD.
