---
key: "E2-T2"
title: "Spikes S-L1 and S-E1: answer, embed and rerank through Kong"
type: "spike"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T1"]
arch_refs: ["deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-adr-044", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "deep-dive/10-open-questions.md#101-phase-0-spikes", "decision-logs.md#adr-056-embeddings-text-embedding-3-small-rerank-by-gpt-6-luna", "decision-logs.md#adr-057-json-citation-contract-with-own-verifiers", "deep-dive/12-ai-system.md#1215-openai-token-limits-tiers-and-shed-ladder-d43-adr-060", "decision-logs.md#adr-061-no-rerank-score-means-passages-only", "decision-logs.md#adr-060-control-openai-tokens-not-slots"]
issue: {"repo":"Keshav0375/FinAdvisor","number":374,"id":7043454572,"node_id":"I_kwDOSfd6OM8AAAABo9KWbA","url":"https://github.com/Keshav0375/FinAdvisor/issues/374"}
branch: "spike/E2-T2-spikes-s-l1-s-e1"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/538"
updated: "2026-12-27"
---
## Summary
Measure the OpenAI answer, embedding and rerank calls through Kong, record pass or fallback for each, and give the value for the `/llm/*` loop-guard rate limit.

## Description
Latency, rate tier and quote accuracy are UNCONFIRMED and block the gateway (E2-T6). This ticket writes scripts and notes only, no product code. The gateway (E2-T6) and the Kong service (E2-T5) do not exist yet, so the scripts call the spike Kong of E2-T1 with `httpx`: `{KONG_LLM_BASE_URL}/{route}` (default `http://127.0.0.1:8100/llm`). The spike Kong listens on `127.0.0.1` only and has no `apikey`; the header `apikey: $KONG_LLM_API_KEY` is sent only when the variable is set, so the same scripts also run on the Kong of E2-T5. Read `docs/spikes/S-K1.md` first and apply its fallbacks. No `openai` SDK, no direct provider call.

### Create
- `backend/scripts/spikes/s_l1.py`, `s_e1.py` (new). Flags: `--live`, `--n` (default 20, ASSUMPTION), `--budget-usd` (default 1 for `s_l1.py`, 4 for `s_e1.py`, ASSUMPTION: 1,000 rerank calls at 15 and at 30 candidates cost about $3; abort non-zero when estimated spend passes it), `--out`. `s_e1.py` also has `--rerank-n` (default 1000, for each candidate count) and `--hedge-ms` (default off).
- `backend/scripts/spikes/s_l1_passages.json` (new): synthetic firm-policy text, 30 candidate passages and fixed questions, including one the passages cannot answer.
- `backend/tests/spikes/test_s_l1_script.py`, `test_s_e1_script.py` (new): `httpx.MockTransport`, no network.
- `docs/spikes/S-L1.md`, `docs/spikes/S-E1.md` (new).
- `backend/scripts/spikes/s_k1/kong-live.yml` (new): the E2-T1 config with four POST routes: `/llm/answer`, `/llm/degrade`, `/llm/aux` (`ai-proxy`, one model per route) and `/llm/embeddings` (`preserve`); `retries: 0`; the provider key is an env vault reference, never a literal.
- `backend/scripts/spikes/s_k1/up.sh` (new): `up.sh stub` starts the spike Kong with the stub, `up.sh live` starts it with `OPENAI_API_KEY` and the real upstream (exits non-zero when the key is blank), `up.sh down` removes the containers. Kong is published on `127.0.0.1:8100` only.
- Change `backend/scripts/spikes/s_k1/stub_openai.py` so a keyless run works: schema-valid streamed answer with `usage.prompt_tokens_details.cache_write_tokens`, rerank scores for the sent ids, a 1024-number vector.

### S-L1: answer and degrade (`/llm/answer` = `gpt-6.1-terra`, `/llm/degrade` = `gpt-6-luna`)
Request body (arch 12.4): `reasoning_effort: "none"`, `max_completion_tokens: 1200`, `stream: true`, `stream_options: {include_usage: true}`, `store: false`, `prompt_cache_options: {"mode": "explicit"}`, a static system policy of about 1.8k tokens first (one content part with `prompt_cache_breakpoint: {"mode": "explicit"}`), then six passages labelled `S1`..`S6`, question last; `response_format` = strict `json_schema` named `cited_answer`:
`{"sufficient": bool, "sentences": [{"text": str, "citations": [{"source": "S1".."S6", "quote": str}]}]}`, `sufficient` first, all fields required, `additionalProperties: false`. The name and the strict-mode form are ASSUMPTION: confirm here.

Record per model: time to first content delta p50/p95; time until the first sentence object is complete p50/p95; output tokens/s; full call time p95; output tokens; schema-valid share; quote accuracy (share of quotes that are a whitespace- and case-normalized substring of the cited passage; rule is ASSUMPTION); `sufficient=false` on the unanswerable question; `cached_tokens` and `cache_write_tokens` from `usage` on repeated identical prefixes (cached prefix); the full-answer estimate 0.5 s + full call p95 (0.5 s = stages before the call, ESTIMATE from 12.2) against the 8 s target; whether `store: false` is accepted; rate tier from the `x-ratelimit-*` headers (requests and tokens per minute; TBD if Kong drops them).

### S-E1: embed and rerank
- Embedding: `/llm/embeddings`, `text-embedding-3-small`, `dimensions: 1024`, one query per call: latency p50/p95, vector length.
- Rerank: `/llm/aux` (`gpt-6-luna`, `reasoning_effort: "none"`, structured output `{id, score 0-100}` per candidate; wrapper and schema name are TBD in arch, so name them and record them as ASSUMPTION). Send `prompt_cache_options: {"mode": "explicit"}` and no breakpoint. One call scores all candidates, at 15 and at 30 candidates, `--rerank-n` calls each, hard timeout 1,500 ms, no retry: latency p50/p95, and the failure rate = (timeouts + HTTP and transport errors + replies with missing or malformed scores) / calls. Unknown ids are ignored and counted apart. Pace the calls below the tier's tokens per minute. Score stability over `--n` repeats of the same input (per-id score range and how often the top 6 set is identical). With `--hedge-ms 700`, a second equal call starts after 700 ms and the first valid reply wins; the call fails only if both fail.

Arch 12.2 (D44): "Target p95 < 700 ms. Hard timeout 1,500 ms (`RERANK_TIMEOUT_MS`). One call, no retry. Pass rule (E2-T2, E5-T10): timeouts plus errors <= 0.3% of at least 1,000 calls". The 15 against 30 quality comparison is E5-T10, not here.

### Pass thresholds (write them above the numbers; all from arch)
| Item | Threshold | Fallback on fail |
|---|---|---|
| terra first content delta | p50 <= 700 ms, p95 <= 1800 ms (UNCONFIRMED budget) | shorter quotes, or Keshav sets a new target |
| first sentence complete after first delta | p50 <= 350 ms, p95 <= 700 ms (to measure again) | same |
| terra output rate | >= about 124 tok/s for 800 tokens (ESTIMATE) | cut output tokens (shorter quotes), or Keshav sets a new target |
| terra full answer | 0.5 s + full call p95 < 8 s | same |
| rate tier | record; compare with the L1 need: terra 0.41M and luna 0.55M tokens/min (12.15, ESTIMATE) | a higher tier (Keshav buys credit) |
| strict-schema streaming | every output valid (ASSUMPTION) | TBD: stop and report to the boss |
| quote accuracy, cached prefix, score stability, luna TTFT | record only (no arch threshold) | boss decides |
| embedding query | p95 <= 350 ms | retrieval falls back to full-text search with OR words |
| rerank at 15 and at 30 candidates, latency | p95 < 700 ms | record and report to the boss |
| rerank at 15 and at 30 candidates, failures | <= 0.3% of at least 1,000 calls each | run again with `--hedge-ms 700`; if that also fails, tell Keshav the full-answer rate that can be reached. Never switch the gate off |

Each note states thresholds, numbers, `Verdict: PASS|FAIL` per row, a `## Fallback` section (or "no fallback"), and the addendum text for the sage decision log: `Addendum S-L1 (<date>): ...` for ADR-057 in `S-L1.md`, `Addendum S-E1 (<date>): ...` for ADR-056 in `S-E1.md`.

### Without an OpenAI key
Run against the stub (`bash backend/scripts/spikes/s_k1/up.sh stub`) without `--live`. Without `--live` every number is written as `UNVERIFIED (stub, no OpenAI key)` and no verdict is PASS. The ticket is then done on the scripts and notes; the live run stays open and the report to the boss says so.

### Rate limit
The `/llm/*` limit is a loop guard, not a throttle (arch 6.5). Write the value for `KONG_LLM_RATE_LIMIT_PER_MINUTE` in `S-L1.md`; E2-T5 sets it in the Kong files. The value is the larger of 600 and the highest requests per minute of the live tier (ASSUMPTION), and it must cover the ingest load. Without a live run write `TBD`; E2-T5 then uses 600.

Out of scope: `kong/` product files (E2-T5), gateway code (E2-T6), embed and rerank clients (E2-T8, E2-T9), German and French quality, fitting the gate.

## Tests
- Unit: `backend/tests/spikes/test_s_l1_script.py`, `backend/tests/spikes/test_s_e1_script.py`, `backend/tests/spikes/test_spike_result_files.py`
- Integration: `backend/scripts/spikes/s_k1/up.sh stub`, then both scripts without `--live` (docker and the stub; run by hand, not a CI job)

## Acceptance criteria
- [ ] `cd backend && poetry run pytest tests/spikes/test_s_l1_script.py tests/spikes/test_s_e1_script.py` passes with no network (`test_s_l1_script.py::test_request_body`, `::test_metrics`, `::test_over_budget_aborts`; `test_s_e1_script.py::test_request_body`): request bodies hold the fields above; TTFT, tokens/s, the full-answer estimate, quote accuracy and id checks are computed correctly from canned responses; the request bodies hold the explicit cache mode, with a breakpoint in S-L1 and none in the rerank; over-budget aborts non-zero.
- [ ] `tests/spikes/test_s_e1_script.py::test_rerank_failure_rate`: with canned timeouts, 500s and bad scores at both 15 and 30 candidates, the rate is correct; 3 failures in 1,000 is PASS, 4 is FAIL, fewer than 1,000 calls gives no PASS; with `--hedge-ms` one good reply of the two counts as success.
- [ ] Given a run against the stub without `--live` (no key needed), then both notes mark every number `UNVERIFIED` and contain no `Verdict: PASS` (`backend/tests/spikes/test_spike_result_files.py::test_s_l1_s_e1_notes`, added here).
- Optional, not needed to close the ticket (without a key the notes say UNVERIFIED): given `--live` with a key, when `poetry run python scripts/spikes/s_l1.py --live` and `s_e1.py --live` finish, then each threshold row has numbers and a verdict, each FAIL names its fallback, and the addendum line exists (same test).
- [ ] `S-L1.md` has one line `KONG_LLM_RATE_LIMIT_PER_MINUTE: <number of 600 or more, or TBD>` (same test).
- [ ] Given docker and no OpenAI key, when `up.sh stub` runs, then the four routes answer from the stub; `up.sh live` exits non-zero without a key; `up.sh down` leaves no container (output in the PR).
