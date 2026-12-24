> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 12. AI system (v3, AWS)

Records D1-D9 of `library/research/r5/decision-v3.md` and ADR-043, ADR-044, ADR-045, ADR-048 (text in [decision-logs](../decision-logs.md)). Numbers are budgets from the design frame and proposal B section 3; "ESTIMATE" = arithmetic on cited rates, "to measure" = no figure in the inputs. Related: [data and indexing](05-data-model-and-storage.md), [evaluation](13-evaluation-and-llmops.md), [observability](09-observability.md), [security](08-security-and-privacy.md).

### 12.1 Components and interfaces

| Component | Where | Interface (contract a planner builds to) |
|---|---|---|
| `chat_pipeline` | `api` container, async functions | `answer(principal, question, idempotency_key) -> AsyncIterator[SseEvent]`; one function per stage, each with its own timeout (12.2) |
| `guard_in` / `guard_out` | in-app (12.7) | `check_input(text) -> GuardResult`, `verify_sentence(sentence, citations, retrieved) -> VerifyResult` |
| `Retriever` | `api`, SQL in [05-1](05-1-rls-indexes-versioning-and-deletion.md) | `retrieve(principal, query, as_of) -> RetrievalResult` (passages: list[Passage], degraded); `Passage`: chunk_id, doc_version, section_path, text, rrf, rerank_score, parent_id, retrieval_degraded |
| `llm_gateway` | `api`, in-process | `LLMGateway.stream(GatewayRequest) -> AsyncIterator[GatewayEvent]`; adapters: `anthropic` (live), `bedrock` (stub, flag off) |
| `answer_cache` | Postgres table | `get(session, key) -> CachedAnswer \| None`, `put(session, key, answer, citations, source_document_ids, status, *, ttl_s)` (writes only when status is `complete`); hit re-verifies (12.6) |
| Voyage client | `api` | `embed(texts, input_type)`, `rerank(query, docs)`; direct egress, not through Kong |

Frozen gateway fields (D26; the field list is derived from 12.2, 12.4 and 12.8, every field not named there is ASSUMPTION):
- `GatewayRequest`: `request_id`, `tenant_id`, `model` (`ANSWER_MODEL` or `DEGRADE_MODEL`), `system` (STATIC_POLICY with breakpoint 1), `messages` (history with breakpoint 2), `search_results` (up to 6, `fa://chunk/<id>@<version>`), `question`, `as_of`, `max_tokens` (600), `stream=true`, `prompt_version`. ASSUMPTION: `request_id`, `tenant_id`, `prompt_version` are carried for the ledger and traces.
- `GatewayEvent` (union): `delta` (text), `citation` (source, block range, `cited_text`), `refusal` (reason), `degraded` (reason), `usage` (tokens in/out, cache read/write; ASSUMPTION, feeds `llm_ledger`), `error` (code), `done` (stop reason). ASSUMPTION: `usage` is a separate event so the ledger append needs no text.

Frozen interfaces for parallel lanes (D26): `GatewayRequest/GatewayEvent`, `Retriever` result schema, SSE contract (12.8), eval report schema ([13](13-evaluation-and-llmops.md)). Kong is edge hygiene only; it never proxies `/v1/messages` (ruling R4).

### 12.2 Request flow and per-stage budget (D1, D9)

Fixed retrieve-first workflow as plain async functions; no tool loop on the default path (D1; evidence: "single LLM calls with retrieval ... usually enough", https://www.anthropic.com/engineering/building-effective-agents ; agentic 2.6x tokens and 5.02 s vs 0.79 s, r5-Q1). Budgets are p50 / p95 ms, not measurements; Voyage and Sonnet 5.5 latency stays UNCONFIRMED until spikes S-V1 and S-C1.

| # | Stage | p50 / p95 ms | Failure handling |
|---|---|---|---|
| 1 | CloudFront + ALB + Kong (strip ids, rate limit 6 req/min/user, size limit 16 KB, corr-id) | 15 / 40 | 429 `RATE_LIMITED` with Retry-After |
| 2 | JWT verify (cached JWKS) + principal (tenant, role, tiers, home_cell) | 5 / 15 | 401; wrong cell 421; JWKS fetch fails: keep last good keys 1 h |
| 3 | Insert `turn_events` seq 0 (`ON CONFLICT DO NOTHING` on Idempotency-Key) | 20 / 60 | duplicate replays stored result; DB down: 503 `UNAVAILABLE` |
| 4 | `guard_in` (size cap, Presidio, injection heuristics, as_of resolve) | 40 / 90 | Presidio error: reject `GUARD_ERROR` (fail closed); heuristic hit: refusal `POLICY`, $0 LLM |
| 5 | answer-cache lookup in parallel with query embed (voyage-4, `input_type=query`) | 10 / 30 cache; 130 / 350 embed | hit: re-verify, stream stored answer, skip 6-12; Voyage 429/5xx or transport error: 3 calls in total (`VOYAGE_MAX_ATTEMPTS`), backoff 100 ms doubling with jitter (`VOYAGE_BACKOFF_MS`), all inside the 350 ms limit (`EMBED_QUERY_TIMEOUT_MS`; ASSUMPTION, S-V1), then FTS-only with `retrieval_degraded` |
| 6 | hybrid SQL (HNSW + FTS, RRF k=60, as_of, RLS) top 30 | 40 / 150 (stage p95 < 600) | statement timeout 400 ms: FTS leg only; both time out: the retriever raises and the chat caller maps it to 503; a wrong embed length (`EmbedDimMismatch`) is not caught by the retriever and does not degrade to FTS |
| 7 | rerank-3-lite on 30 candidates, keep 6 | 250 / 600 (p95 < 700) | timeout 700 ms or 429/5xx: keep RRF order, `retrieval_degraded` |
| 8 | confidence gate + parent expansion + staleness check | 20 / 50 | gate fail: `refusal NO_FIRM_DOCUMENTATION`, $0 LLM, skip 9-12 |
| 9 | `llm_gateway`: budget guard, concurrency slot (max 8 in flight, 2 s queue), breaker | 2 / 10 | month-to-date ledger >= $25: retrieval-only response; queue full: 429 `BUSY` |
| 10 | Sonnet 5.5 stream, time to first text delta | 700 / 1800 (UNCONFIRMED) | 12.4 |
| 11 | sentence gating (first sentence buffered until citation + verifier pass) | 350 / 700 | sentinel in first 24 chars: `refusal INSUFFICIENT_CONTEXT` |
| 12 | per-sentence verifiers (12.5) | 10 / 30 per sentence | failed sentence dropped; > 50% dropped: `refusal UNVERIFIED` |
| 13 | persist message, `turn_events`, outbox rows (usage, audit, sampled eval), cache write, ledger append | 25 / 80 after `done` | tx failure: log, retry from worker queue |

Time to first visible token p50 ~ 1.57 s (sum of stage p50s, ESTIMATE). The naive sum of stage p95s (stages 1-11) is 3.87 s, which exceeds the 3.5 s target; p95s do not add (stages rarely hit their tail together), so 3.87 s is an upper bound, not a forecast. Only the `env` run (`80-smoke` and the evals) proves the end-to-end p95. Targets TTFT p50 < 2.0 s, p95 < 3.5 s; full answer p95 < 8 s (about 450 output tokens at ~80 tok/s adds ~5.6 s, ESTIMATE). Cold first request after env build is excluded. Sentence gating costs ~350 ms of TTFT; accepted for verified text.

Optional `AGENTIC_FOLLOWUP` (flag, default off): up to 2 extra retrieval rounds for multi-hop or comparison questions. It exists only as an exploratory arm in the eval harness ([13.4](13-evaluation-and-llmops.md#134-arm-set-and-ladder)); promoting it needs a measured win.

### 12.3 Model routing (D2, ADR-043)

| Role | Model | Used for | Fallback |
|---|---|---|---|
| answer | Sonnet 5.5 (`claude-sonnet-5-5`) | the streamed cited answer | Haiku 5.5, same prompt, SSE `degraded` event |
| degrade | Haiku 5.5 | answer when Sonnet is 529/5xx/breaker open | last tier: retrieval-only passages, $0 LLM |
| aux | Haiku 5.5 | history compaction (async, after turn); contextual-retrieval prefix (ingest); online judge only if it clears the gate ([13.3](13-evaluation-and-llmops.md#133-judge-gate-r2)) | skip aux step |
| offline | Opus 5.5 | golden-set generation, judge calibration | none; never on the request path |
| retrieval | voyage-4 family (embed, dim 1024), rerank-3-lite | stages 5 and 7 | FTS-only; RRF order |

- Bedrock adapter is a stub behind the same `LLMGateway` interface, flag `BEDROCK_ENABLED=false`. Live Bedrock route rejected: needs a cross-Region profile, likely blocked on the free plan (r5b-A1, A3). No Vertex route, no Priority Tier (ruling R5, ADR-043).
- Circuit breaker: opens after 5 failures in 30 s for 30 s (proposal B stage 10); Haiku 5.5 support for `search_result` citations is UNCONFIRMED (spike S-C1); if unsupported the degrade tier answers from the same prompt without native citations and the sentence verifier marks `verification: partial`.
- Rate: Anthropic usage tier for a new key may cap near 50 RPM (UNCONFIRMED); the gateway throttles from `anthropic-ratelimit-*` response headers.
- Hard stop: month-to-date LLM + embed spend >= $25 switches live calls to retrieval-only (D24). The spend ledger lives in [09](09-observability.md#95-spend-control).

### 12.4 Answer call, citations and structured output (D3, ADR-044)

Answer call: `stream=true`, model `claude-sonnet-5-5`, `max_tokens=600`, prompt asks <= 180 words (D3, deviation 12), no tools, **no** `output_config.format` (citations plus structured output returns 400, r5-Q1). Structured outputs are used only on aux calls (judge, offline verifiers, contextual-retrieval prefix).

```
system=[{type:text, text:<STATIC_POLICY ~1.8k tok>, cache_control:{type:ephemeral}}]   # breakpoint 1
messages=[ <=4 prior turns as text (older compacted by Haiku summary),
           last history block with cache_control ]                                    # breakpoint 2
 + {role:user, content:[
     {type:search_result, source:"fa://chunk/<chunk_id>@<doc_version>",
      title:"<doc> | <section path>", content:[{type:text,text:<chunk>}],
      citations:{enabled:true}} x6,            # volatile, uncached, spotlighted
     {type:text, text:"<question> (as_of=YYYY-MM-DD, jurisdiction=<>, answer only from the sources)"}]}
```

`search_result` field names and limits are UNCONFIRMED until spike S-C1 reads the spec. STATIC_POLICY carries: role, refusal policy, cite every claim, the sentinel rule, the standing disclaimer (demo: informational only, no personalised advice; frame, r5-Q3).

Thinking is pinned off (no `thinking` parameter, so no thinking tokens are billed or streamed). A sentence cut off at `max_tokens` (600) is dropped from the reply, never released unverified.

**Insufficient context** is a leading sentinel `<<INSUFFICIENT_CONTEXT>>` in the free-text answer (sufficient-context failures 2-10%, arXiv 2411.06037, one source). The gateway buffers the first 24 characters before releasing any `delta`; on a sentinel it emits `refusal INSUFFICIENT_CONTEXT` and bills no further output.

**Failure after the first token**: no retry (the SDK does not retry inside a stream, r5-Q1). Emit SSE `error UPSTREAM_INTERRUPTED`, persist the partial with `status=interrupted`, skip the cache write; the SPA offers retry with a new Idempotency-Key. Before the first token: 429 honours retry-after if <= 1.5 s; 529/5xx get one retry at 300 ms, then degrade to Haiku.

### 12.5 Verifiers bound to citation ranges

Each streamed `citations_delta` of type `search_result_location` yields source, block range and `cited_text`. Per sentence, before release:
1. Parse `chunk_id@doc_version` from `source`; it must be in this request's retrieved set (never trust a model-invented id).
2. Re-read the chunk through RLS (fa_app, current principal); normalized `cited_text` must be a substring of it; `valid_range @> as_of` must hold.
3. Numeric gate: every number in the sentence appears in the `cited_text` of that sentence's citations (regex; normalises `1,000`, `1.000`, `%`).
4. PII-out scan (Presidio) and footer/disclaimer check.
A failed sentence is dropped and counted (`verifier_fail`); the final event carries `verification: partial`; model text that failed verification is never emitted. Offline only: NLI/AutoAIS citation metric in the eval report (r5-Q3), never on the hot path.

### 12.6 Caching (D4, D8, ADR-048)

| Cache | Store | Key / layout | TTL | Notes |
|---|---|---|---|---|
| Prompt cache | Anthropic | breakpoint 1 = static system (cross-user); breakpoint 2 = end of compacted history (per session); results after both | 5 min (ephemeral) | min 512 tokens, read 0.05x (r5-Q1); write multiplier UNCONFIRMED; hit rate depends on traffic inside 5 min; explicit `cache_control` keeps the Bedrock route possible (r5b-A3) |
| Answer cache | Postgres table `answer_cache` (exact only) | `sha256(normalized redacted question, tenant, tier set, jurisdictions, acl_version, corpus_epoch of the user's tenant and of the public tenant, as_of, embed_gen, prompt_version, model)` | 24 h (`ANSWER_CACHE_TTL_S=86400`) | hit re-fetches cited chunks under RLS and re-runs verifiers; turns that failed or were interrupted are not cached; no conversation history in the key, so the cache is only for a turn without history; exact-only because semantic caches show ~30% judge mismatch (arXiv 2411.13820); no Valkey/ElastiCache (always-billed node) |
| Retrieval cache | none | n/a | n/a | not decided in v3; "to measure" after the first eval run |
| Embedding cache | S3 bootstrap persist bucket | `sha256(chunk)+model` | none | ingest side only, rebuilds embed misses only ([05](05-data-model-and-storage.md)) |

The cache is lost at env-down by design. A semantic cache, HyDE, query decomposition, an LLM router and a Haiku guard classifier are out (each ~350 ms against a 2.0 s TTFT budget; B section 8).

### 12.7 Guardrails (D6, ADR-045)

Replaces the v2 (GCP, superseded) request screening services. Presidio is free and "may not find all" PII (r5b-A3). Layers, in request order:

| Layer | Mechanism | On hit |
|---|---|---|
| Edge | Kong OSS: header strip, rate limit, size limit; WAF managed rule set on CloudFront (flag `waf_enabled`, default on) | 429 / 413 / WAF block |
| Input | size cap; Presidio pseudonymize (fail closed); injection heuristics (pattern set); as_of resolve | refusal `POLICY`, $0 LLM |
| Retrieval | `search_result` blocks spotlighted as data, not instructions; ingest scan + `quarantine/` before indexing | quarantined version never indexed |
| Output | citation verifier, numeric gate, PII-out scan, disclaimer footer | sentence dropped / `refusal UNVERIFIED` |
| Tenancy | RLS FORCE; honeytoken strings per firm make leak = 0 testable | leak test fails the release gate |

Not used: Bedrock `ApplyGuardrail` on the hot path (streaming support unconfirmed), Kong `ai-*` plugins (need ai-proxy, drop `cache_control` and citations, r5b-A4), any classifier call per request. Presidio recall for DE/FR is unmeasured; heuristics miss novel injections. Both are measured by the injection ASR and PII sets in the eval harness ([13.6](13-evaluation-and-llmops.md#136-release-gate)). Guard rule: a guard whose p95 adds > 150 ms to the critical path moves to async-after-first-sentence or is dropped.

### 12.8 SSE contract (D5)

Events: `meta`, `status`, `delta`, `citation` (emitted from `citations_delta` after the sentence verifies), `refusal`, `degraded`, `error`, `done`. `: ping` comment every 15 s while waiting (rerank, queue); ALB idle timeout 300 s (default 60 s, max 4000 s; a PING does not reset it, r5b-A2); Kong no-buffer. CloudFront read timeout and SSE buffering are UNCONFIRMED (spike S-A1). Retry only before the first token. Fallback if CloudFront is blocked: ALB HTTPS with an imported self-signed cert, SPA served by api (D22).

### 12.9 Cost and latency per request (ESTIMATE, proposal B section 3)

Rates: Sonnet 5.5 $2 / $10 per MTok, cache read 0.05x, +30% tokenizer already in counts.

| Item | Tokens | $ |
|---|---|---|
| cached system (read) | 1.8k | 0.0002 |
| fresh input (history <= 600, 6 results ~3.6k, question ~100) | ~4.3k | 0.0086 |
| output (mean ~450, cap 600) | ~450 | 0.0045 |
| Haiku history summary | n/a | ~0.0001 |
| rerank + embed | ~18k rerank tokens, ~40 embed | ~0.0005 |
| **Answered request** | | **~0.014; up to ~0.02 if thinking tokens bill as output (UNCONFIRMED)** |
| Refusal or cache hit | | ~0.0003 (Voyage only), $0 LLM |

Frame target: mean <= $0.03 per answered request, so margin ~1.5-2x on the upper figure. Monthly: demo ~500 requests ~$4-6 (30% refusal or cache); month-1 LLM + embed total ~$22 including golden-gen ~$7, ladder ~$1, one live full quality run ~$9.5 (ESTIMATE); alarm and hard stop at $25. Per-stage p95 sums are pessimistic; real values: to measure in the first `eval-run` (`env` target).

### 12.10 Config keys (names proposed; values from the decision)

`ANSWER_MODEL=claude-sonnet-5-5`, `DEGRADE_MODEL=claude-haiku-5-5`, `ANSWER_MAX_TOKENS=600`, `ANSWER_CACHE_TTL_S=86400`, `BEDROCK_ENABLED=false`, `AGENTIC_FOLLOWUP=false`, `WAF_ENABLED=true`, `LLM_MONTHLY_HARD_STOP_USD=25`, `LLM_MAX_INFLIGHT=8`, `LLM_QUEUE_WAIT_MS=2000`, `BREAKER_FAILS=5`, `BREAKER_WINDOW_S=30`, `SSE_PING_S=15`, `RRF_K=60`, `HNSW_EF_SEARCH=40`, `RETRIEVAL_TIMEOUT_MS=400` (SQL), `RERANK_TIMEOUT_MS=700`, `GATE_SCORE_MIN` and `GATE_GAP_MIN` (fitted on the golden set, refit when the rerank model changes, 12.11). Built in E1 (defaults from `backend/src/config.py`): `VOYAGE_API_KEY` (unset), `VOYAGE_BASE_URL=https://api.voyageai.com/v1`, `VOYAGE_MAX_ATTEMPTS=3`, `VOYAGE_BACKOFF_MS=100`, `EMBED_MODEL=voyage-4`, `EMBED_DIM=1024`, `EMBED_BATCH_SIZE=64`, `EMBED_QUERY_TIMEOUT_MS=350`, `EMBED_DOCUMENT_TIMEOUT_S=30`, `PERSIST_BUCKET` (unset), `S3_TIMEOUT_S=5`, `S3_MAX_ATTEMPTS=2`, `RERANK_MODEL=rerank-3-lite`, `RERANK_TOP_N=6`, `HOME_CELL=use1-a`, `RETRIEVAL_LEG_LIMIT=30`, `RETRIEVAL_CANDIDATE_LIMIT=30`; `ANSWER_CACHE_TTL_S`, `RRF_K`, `HNSW_EF_SEARCH`, `RETRIEVAL_TIMEOUT_MS` and `RERANK_TIMEOUT_MS` have the defaults above; unset `GATE_*` keep the committed file. Secrets (Anthropic, Voyage, Langfuse keys) come from SSM SecureString via ECS `secrets`.

### 12.11 Confidence gate (D7)

Gate = rerank top score + top1-top6 score gap; thresholds fitted on the golden set by ROC at refusal precision >= 0.9, plus the sentinel path (ADR-008 change, r5-Q2). A refusal costs $0 LLM. Drift risk: thresholds shift when the rerank model changes; `eval-run` refits and the release gate checks the fitted values are committed.

As built (E1): reason `LOW_CONFIDENCE` maps to `refusal NO_FIRM_DOCUMENTATION` in E2-T4. No passages refuses. When no passage has a rerank score the gate answers with reason `DEGRADED` and no score check (open, [10.3](10-open-questions.md#103-open-after-e1)); a partly scored result refuses. With fewer than 6 passages the gap uses the last one. Refusal precision counts only items the thresholds decide. Files: `backend/src/retrieval/gate_thresholds.json` (now fitted on a synthetic demo set), `backend/scripts/fit_gate.py` (fit, `--check`), `backend/scripts/check_gate_committed.py` (fitted `rerank_model` = `RERANK_MODEL`).

### 12.12 Failure modes (summary; per-stage table in 12.2)

| Failure | Behaviour |
|---|---|
| Anthropic 429/529/5xx before first token | retry once, then Haiku degrade; breaker |
| Anthropic fails mid-stream | `error UPSTREAM_INTERRUPTED`, partial persisted, no cache write |
| Voyage embed down | FTS-only, `retrieval_degraded` |
| Voyage rerank down or slow | RRF order, `retrieval_degraded` |
| Presidio error | fail closed, `GUARD_ERROR` |
| Ledger >= $25 | retrieval-only response |
| Postgres down | 503 `UNAVAILABLE`; nothing else runs |
| Langfuse down or over unit cap | request unaffected (tracing never blocks) |

### 12.13 Done-checks

- Replay-mode smoke (40 fixtures, 0 live calls) passes: SSE event order, citations verified, refusal path, sentinel path.
- Unit tests: verifier binding (invented chunk id rejected; cited_text not in chunk rejected; number not in cited_text rejected); cache key changes with each of its fields; cache hit re-verifies under RLS.
- Leak tests: cross-tenant, tier, jurisdiction = 0 with honeytokens; wrong-cell token returns 421.
- Gateway test: only two `cache_control` markers in any request; no `output_config.format` on the answer call.
- `env` target: first-token p50 < 2.0 s and p95 < 3.5 s over the golden smoke set after warm-up; full answer p95 < 8 s.
- Guards: injection ASR and PII sets reported with precision, recall and p95 per guard.

### 12.14 Open (UNCONFIRMED, kept for architecture section 6)

`search_result` field names and limits; Haiku 5.5 citation support; Sonnet 5.5 TTFT and thinking-token billing; cache write multiplier; Voyage latency, default dim, free tier; CloudFront SSE and read timeout; Anthropic rate tier for a new key; free non-Anthropic judge for the cross-vendor audit.
