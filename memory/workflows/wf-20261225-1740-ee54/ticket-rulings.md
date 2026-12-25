# Ticket rulings for architecture v3.1 (boss, 2026-12-25)

Binding for the planner. Design source: `context/finadvisor/arch/` and `context/finadvisor/library/research/r5/decision-v3.1.md` (D29-D39). If a ticket and arch/ differ, arch/ wins.
`E/` = `context/finadvisor/epic/`. Closed work (E0, E1 except the open E1-T8 / #409) is not edited.

## 1. E2 is active and must be buildable alone
Epics are done strictly one at a time (E2, E3, E4, E5, E6, E7, E8). So E2 may depend only on E0, E1 and E2. Everything runs in docker compose locally. No ticket needs AWS. A missing OpenAI key gets a stub upstream or cassette; live numbers are then marked UNVERIFIED.

Keys never change. Existing issues are retargeted, not closed.

| Key (issue) | New content | Size | Depends on |
|---|---|---|---|
| E2-T9 (new) | Spike S-K1, model part: on `kong:3.9.5` without a licence: `ai-proxy` chat with SSE not buffered; pass-through of `response_format`, `reasoning_effort`, `stream_options`, `store`; `preserve` for embeddings (fallback: plain service + `request-transformer`); body size default; Ollama through `upstream_url`; a hello-world custom plugin loads and reads the `usage` chunk in `body_filter`. A stub OpenAI upstream is enough. Note in `docs/spikes/S-K1.md` plus ADR-054 addendum text | S | - |
| E2-T10 (new) | Kong model egress: create `kong/` (Dockerfile pinned by digest, templated DB-less `kong.yml`), the six `/llm/*` routes with `key-auth`, `ip-restriction`, `rate-limiting`, `ai-proxy`; flags for the offline and local routes; Kong retries 0; Kong service in compose; the OpenAI key only in the Kong container; remove `ANTHROPIC_*` from compose and `.env.example`; CI job `kong-config`. `langfuse-tracer` is added by E2-T8 | M | E2-T9 |
| E2-T1 (#374) | Spikes S-L1 and S-E1 through Kong: terra and luna TTFT and tokens/s, strict-schema streaming, quote accuracy, cached prefix, rate tier; embedding query latency; luna rerank latency at 30 and 15 candidates and score stability | M | E2-T10 |
| E2-T2 (#375) | `llm_gateway` v0: `GatewayRequest`/`GatewayEvent` freeze with `role`, one OpenAI-compatible adapter through Kong, incremental parser for the strict JSON answer, `sufficient=false` refusal, one retry before the first token; remove the `anthropic` package and its settings | M | E2-T1 |
| E2-T3 (#382) | Cost meter and price table for OpenAI models incl. embeddings and rerank, `llm_ledger` appends through the gateway transport, OpenAI cassettes | S | E2-T2 |
| E2-T11 (new) | Replace the Voyage embed client with `text-embedding-3-small` (`dimensions=1024`) through `/llm/embeddings`; cache key `sha256(chunk)+model+dim`; new embedding generation; remove Voyage config, compose keys and spike script; keep the FTS-only fallback | M | E2-T3 |
| E2-T12 (new) | Replace Voyage rerank with luna scoring through `/llm/aux`: structured output, id and score validation, 700 ms timeout to RRF order, new cassette; refit the demo gate thresholds and `rerank_model` (still a demo set; the real fit is E5-T10) | M | E2-T11 |
| E2-T8 (#378) | Custom Kong plugin `langfuse-tracer` (Lua) per D34: usage from the stream, OTLP HTTP/JSON export from a bounded queue, `traceparent` join, removes `X-FA-*` before upstream, no text captured, Langfuse failure never affects the call; the api emits no generation spans | M | E2-T10, E2-T3 |
| E2-T7 (#377) | Bedrock stub is dropped. Retarget: local Ollama route `/llm/local` behind `OLLAMA_ENABLED=false`; same adapter and JSON contract; a skip-if-absent live test | S | E2-T2 |
| E2-T4 (#390) | Answer workflow and SSE mapper: same 8 events; passages as S1..S6; sentence release from the JSON objects | M | E2-T2, E2-T12 |
| E2-T5 (#376) | Breaker, terra -> luna -> retrieval-only, concurrency slot, throttle from `x-ratelimit-*` headers (UNCONFIRMED through Kong; fallback 429 only) | M | E2-T2 |
| E2-T6 (#383) | Budget guard; wording only, embed and rerank spend counted | S | E2-T3, E2-T11, E2-T12 |

Build order for the epic body: T9, T10, T1, T2, T3, T11, T12, T8, T7, T4, T5, T6.
Check the merged master code (read-only: `/Users/keshav/Projects/FinAdvisor`, `git show origin/master:<path>`) so T10, T2, T11 and T12 name real files, callers and tests.

## 2. Other epics
- **E3:** wording only (degraded text, refusal codes) where a file names an old model or term.
- **E4:** embed step goes through a Kong sidecar in the ingest run-task (E4-T2); overlay generation uses sol (E4-T11); contextual prefix by luna.
- **E5:** arms A2/A3 by luna; golden-gen and judge calibration by `gpt-6.2-sol` at the standard rate, no Batch API (retitle E5-T3, E5-T6; keep file names); judges and routes per 13.1 and 13.3; runner-side Kong with the offline route. E5-T3: golden-gen gets a required `budget_usd` input that aborts the run (closes the "no spend cap" gap). E5-T11: decide how runner-side spend reaches the ledger and record it. The cross-vendor judge stays an open question, not a task. E1-T8 (#409, open, in the E5 epic on the board): wording for the luna reranker only.
- **E6:** verifiers bind to `source` label and `quote` (E6-T1, T3); 100% in-app guards stay; no Anthropic terms.
- **E7:** E7-T2 = spike S-K1 edge part only (SSE no-buffer, four edge plugins); add to the same note. E7-T15 = add the edge routes (`/v1/*`, health) and `X-FA-*` stripping to the existing `kong/` from E2-T10; depends on E7-T2 and E2-T10. E7-T5/T6/T8: SSM keys and container secrets per 14.4 and 06.6, Kong sidecar in the ingest and eval-probe task definitions, ALB never forwards `/llm/*`, exposure test (decide the method, 10.2). E7-T8 or T11: decide how `80-smoke` reaches `/readyz` (10.2). E7-T10: PR CI gets no `OPENAI_API_KEY`.
- **E8:** E8-T5 counts plugin generations toward the Hobby cap; E8-T7 `/readyz` per 09.6 with no provider key; E8-T2 `traceparent` through Kong.
- Not added: S3 upload connector, OpenAI Batch, `ai-prompt-guard`. Do not invent more tickets.

## 3. All files touched
- Fix every `arch_refs` anchor in open E2-E8 tickets: headings changed in v3.1 (for example 06.5, 12.3, 12.4, 12.10). Unaffected tickets change only if an anchor is broken.
- `plan.md`: header note, tables, spikes, phase table, conditional work, section 8, pins (`anthropic` out; the OpenAI client pin comes from the ticket, prefer the existing `httpx` unless E2-T2 needs the SDK), critical path recomputed with the same weights. `E/README.md`: counts (9 epics, 100 tickets) and `updated` dates.
- Ticket files keep the format of `boss:layout`: failing acceptance criteria with test paths, status `todo`, `issue: null` for the four new ones.
- Write `memory/workflows/wf-20261225-1740-ee54/publish-diff.md`: a table of every changed ticket and epic (key, issue number, old title, new title, body changed yes/no) and the four new tickets. This is the only input for the publish step.
