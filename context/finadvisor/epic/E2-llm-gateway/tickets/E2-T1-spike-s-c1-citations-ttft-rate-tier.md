---
key: "E2-T1"
title: "Spikes S-L1 and S-E1: answer, embed and rerank through Kong"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T10"]
arch_refs: ["deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-adr-044", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "deep-dive/10-open-questions.md#101-phase-0-spikes", "decision-logs.md#adr-056-embeddings-text-embedding-3-small-rerank-by-gpt-6-luna", "decision-logs.md#adr-057-json-citation-contract-with-own-verifiers"]
issue: {"repo":"Keshav0375/FinAdvisor","number":374,"id":7043454572,"node_id":"I_kwDOSfd6OM8AAAABo9KWbA","url":"https://github.com/Keshav0375/FinAdvisor/issues/374"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Measure the OpenAI answer, embedding and rerank calls through Kong, record pass or fallback for each, and set the `/llm/*` rate limit.

## Description
Latency, rate tier and quote accuracy are UNCONFIRMED and block the gateway (E2-T2). This ticket writes scripts and notes only, no product code. The gateway does not exist yet, so the scripts call Kong (E2-T10) with `httpx`: `{KONG_LLM_BASE_URL}/{route}` (default `http://127.0.0.1:8100/llm`), header `apikey: $KONG_LLM_API_KEY`. No `openai` SDK, no direct provider call.

### Create
- `backend/scripts/spikes/s_l1.py`, `s_e1.py` (new). Flags: `--live`, `--n` (default 20, ASSUMPTION), `--budget-usd` (default 1, ASSUMPTION; abort non-zero when estimated spend passes it), `--out`.
- `backend/scripts/spikes/s_l1_passages.json` (new): synthetic firm-policy text, 30 candidate passages and fixed questions, including one the passages cannot answer.
- `backend/tests/spikes/test_s_l1_script.py`, `test_s_e1_script.py` (new): `httpx.MockTransport`, no network.
- `docs/spikes/S-L1.md`, `docs/spikes/S-E1.md` (new).
- Change `tests/kong/stub_openai.py` so a keyless run works: schema-valid streamed answer, rerank scores for the sent ids, a 1024-number vector.

### S-L1: answer and degrade (`/llm/answer` = `gpt-6.1-terra`, `/llm/degrade` = `gpt-6-luna`)
Request body (arch 12.4): `reasoning_effort: "none"`, `max_completion_tokens: 1200`, `stream: true`, `stream_options: {include_usage: true}`, `store: false`, a static system policy of about 1.8k tokens first, then six passages labelled `S1`..`S6`, question last; `response_format` = strict `json_schema` named `cited_answer`:
`{"sufficient": bool, "sentences": [{"text": str, "citations": [{"source": "S1".."S6", "quote": str}]}]}`, `sufficient` first, all fields required, `additionalProperties: false`. The name and the strict-mode form are ASSUMPTION: confirm here.

Record per model: time to first content delta p50/p95; time until the first sentence object is complete p50/p95; output tokens/s; full call time p95; output tokens; schema-valid share; quote accuracy (share of quotes that are a whitespace- and case-normalized substring of the cited passage; rule is ASSUMPTION); `sufficient=false` on the unanswerable question; `cached_tokens` from `usage` on repeated identical prefixes (cached prefix); whether `store: false` is accepted; rate tier from the `x-ratelimit-*` headers (requests and tokens per minute; TBD if Kong drops them).

### S-E1: embed and rerank
- Embedding: `/llm/embeddings`, `text-embedding-3-small`, `dimensions: 1024`, one query per call: latency p50/p95, vector length.
- Rerank: `/llm/aux` (`gpt-6-luna`, `reasoning_effort: "none"`, structured output `{id, score 0-100}` per candidate; wrapper and schema name are TBD in arch, so name them and record them as ASSUMPTION). One call scores all candidates, at 30 and at 15 candidates: latency p50/p95, missing or unknown ids, score stability over `--n` repeats of the same input (per-id score range and how often the top 6 set is identical).

### Pass thresholds (write them above the numbers; all from arch)
| Item | Threshold | Fallback on fail |
|---|---|---|
| terra first content delta | p50 <= 700 ms, p95 <= 1800 ms (UNCONFIRMED budget) | shorter quotes, or Keshav sets a new target |
| first sentence complete after first delta | p50 <= 350 ms, p95 <= 700 ms (to measure again) | same |
| terra output rate | >= about 124 tok/s for 800 tokens (ESTIMATE); full call p95 < 8 s (other stages come on top) | same |
| rate tier | record; compare with about 2.2M luna tokens/min at 2 QPS (ESTIMATE) | shorter quotes or new target by Keshav; fewer rerank candidates or a higher tier |
| strict-schema streaming | every output valid (ASSUMPTION) | TBD: stop and report to the boss |
| quote accuracy, cached prefix, score stability, luna TTFT | record only (no arch threshold) | boss decides |
| embedding query | p95 <= 350 ms | retrieval falls back to full-text only |
| rerank at 30 candidates | p95 < 700 ms | raise the budget, cut to 15 candidates, or RRF order only |

Each note states thresholds, numbers, `Verdict: PASS|FAIL` per row, a `## Fallback` section (or "no fallback"), and the addendum text for the sage decision log: `Addendum S-L1 (<date>): ...` for ADR-057 in `S-L1.md`, `Addendum S-E1 (<date>): ...` for ADR-056 in `S-E1.md`.

### Without an OpenAI key
Run against the stub (compose with `tests/kong/docker-compose.stub.yml`) without `--live`. Without `--live` every number is written as `UNVERIFIED (stub, no OpenAI key)` and no verdict is PASS. The ticket is then done on the scripts and notes; the live run stays open and the report to the boss says so.

### Rate limit
Set `KONG_LLM_RATE_LIMIT_PER_MINUTE` from the live tier in `.env.example`, `docker-compose.yml` and the default in `kong/entrypoint.sh`. Use the answer model's requests per minute (ASSUMPTION; Kong counts requests, not tokens) and check it covers the ingest load. Without a live run keep the placeholder and write `TBD` in `S-L1.md`.

Out of scope: gateway code (E2-T2), embed and rerank clients (E2-T11, E2-T12), German and French quality, fitting the gate.

## Acceptance criteria
- [ ] `cd backend && poetry run pytest tests/spikes/test_s_l1_script.py tests/spikes/test_s_e1_script.py` passes with no network: request bodies hold the fields above; TTFT, tokens/s, quote accuracy and id checks are computed correctly from canned responses; over-budget aborts non-zero.
- [ ] Given a run against the stub without `--live` (no key needed), then both notes mark every number `UNVERIFIED` and contain no `Verdict: PASS` (`backend/tests/spikes/test_spike_result_files.py::test_s_l1_s_e1_notes`, added here).
- Optional, not needed to close the ticket (without a key the notes say UNVERIFIED): given `--live` with a key, when `poetry run python scripts/spikes/s_l1.py --live` and `s_e1.py --live` finish, then each threshold row has numbers and a verdict, each FAIL names its fallback, and the addendum line exists (same test).
- [ ] The rate-limit value is equal in `.env.example`, `docker-compose.yml` and `kong/entrypoint.sh`, and `S-L1.md` gives it or `TBD` (same test); `bash tests/kong/check_kong.sh` passes.
