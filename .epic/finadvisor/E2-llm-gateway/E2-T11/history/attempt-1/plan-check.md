verdict: FAIL plan-arch-mismatch

Paths: `plan` = E2-T11/plan.md; `ticket` = the E2-T11 ticket file; code paths are under the worktree `backend/` (base c6484e5).

| check | result | evidence (file:line or command) |
|---|---|---|
| 29 criteria have a named test | ok, except #10 | plan:18-46 against ticket:110-138, same order, ticket test names used; assertions read in plan:256-264, 196-199, 285-308 |
| #10 `test_facts_hold_no_text` proves ticket:119 | fail | plan:257 marks question, answer, dropped sentence, passage text; ticket:119 names "a prompt" with marker words; no assertion marks the system prompt |
| 12 carried items have a named test | ok | plan:52-63, against research.md:58-71 |
| `after merge` not used | ok | no criterion carries it |
| paths and symbols exist or are new | ok | read gateway.py, types.py, gate.py, interfaces.py, retriever.py, main.py, answer_cache.py, principal.py, rerank.py, pii/__init__.py; tests/helpers, tests/spikes/__init__.py:4-5, llm_gateway/support.py:227,251 |
| interrupted cassette releases a sentence before it breaks (#4) | ok | tests/fixtures/cassettes/openai_answer_interrupted.json: one whole sentence, no finish |
| callers listed | ok | grep `LLMGateway(` = the six of plan:115; grep `gate(` = tests/unit/test_gate.py, test_rerank.py:425-427 only; `sse_starlette` only pyproject.toml:17,68 |
| signatures offered = used; no file in two slices; no later import | ok | plan:96,117,144,162-191,221-229 against uses in items 26-37 and slice 7; file lists plan:69,81,109,130,156,206,271 |
| change-together | ok | config/env/compose plan:81-85; root lock plan:71-72; test count 19 = 19 rows plan:290-308; repo-layout plan:280 |
| arch match (keys, TTL, events, reasons, codes, defaults) | ok, except settle below | 06-interfaces 6.1/6.2, 04 4.13, 12.2 turn rules, 12.11 |
| no stale provider, no text in logs, no transaction across the stream, scope | ok | plan:9, items 28, 30, 33, 39; plan:348-350 |
| import rules | ok | tests/unit/test_import_rules.py: ChatRequest, ApiError, textmatch outside `src/api` |
| prove-it commands | not checked | not run; no code exists yet |
| fastapi 0.168.1 API and telemetry argument | not checked | 0.168.1 is not installed here; relied on research/probe-fastapi.md |
| path: deadline | ok | stages under `asyncio.timeout`, `aclosing` closes before settle, one `error`, no `done` (plan:234-235,243) |
| path: cancel at shutdown | fail | plan:235 puts each `finally` step in its own `try`; a `CancelledError` is not an `Exception`. The stages end at 60 s (the deadline), so the cancel at 65 s (plan:279) hits a turn stuck in `finally`, for example in `store.save`, which has no time limit. It leaves `finally` at (a): no `settle`, no end mark to the client, writer not awaited. plan:279 says "their `finally` still saves and settles", which is false here |
| path: save fails | ok | one retry, log, no cache put, settle runs; seq 0 stays `running` (ticket:81) |
| path: settle raises | ok | own `try`; end marks still go out (plan:235d) |
| path: Valkey down | ok | cache miss, writer logs and goes on, 2 s drain, resume replays (plan:189,191,239) |
| path: client gone | ok | own task, unbounded queue, `pending.cancel()` in `sse_frames` |
| Decision: skipped stage has `duration_ms` 0 | ok | ticket:73 "`done`, `skipped` or `failed` and its `duration_ms`" |
| Decision: guard failure saves no message rows | ok | no redacted question exists, so nothing may be stored; seq 0 `failed` (ticket:30); a replay gives the retryable error |
| Decision: `settle` for every turn, also with no reservation | ok | ticket:51 "at the end of every turn"; a replay starts no task, so #20 "once" holds |

## Fix
1. Item 28/41: `settle` (and the end mark on both queues) must run also when the shutdown cancel arrives during save or cache put (nest `try/finally`, not only sibling `try` blocks), or save and put must have a time limit that ends before `turn_deadline_s + 5`, plus the nested `finally`; item 41 must gather with `return_exceptions=True`. Slice 6 must hold a test: cancel the turn task while `store.save` hangs, `settle` recorded once. That test is in `test_budget_calls.py` or `test_turn_limits.py`.
2. Slice 6 `test_facts_hold_no_text`: also put a marker in the prompt (patch `pipeline.load_static_policy` to return it) and assert it is in no `status`.

## Notes (not failures, fix in the same pass if cheap)
- plan:238 writes `cache_key(...)` with positional arguments; the function is keyword-only (src/cache/answer_cache.py:59-72).
- Item 32: `reranked` does not exist when rerank is skipped or there are no passages; then `retrieval_degraded = result.degraded`.
