verdict: PASS
sha: 621d918b2b16334653e3a2f8fba7e3e2391d879d

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/llm_gateway/gateway.py:74-79 (same outcome at 8d4aadf) | If the caller cancels while a 200 is being read and the close then raises `httpx.RequestError`, the close error replaces `CancelledError`. With nothing emitted yet, the call is sent again and the cancel is lost. | Stub: 200 with chunk `{content: HEAD}`, then hang; `aclose` raises `ReadError`; `asyncio.timeout(0.1)` around the stream. 2 calls, events delta0 cit0 delta1 cit1 usage done(stop), no `TimeoutError`. After a refusal delta: 1 call, `refusal POLICY`, no `TimeoutError`. With a close that works: 1 call, `TimeoutError`. Not reached with the real client: httpcore closes the body inside the read under a cancel shield and the later close does nothing; 80 real-socket cancel runs (hang and reset) gave 1 call and `TimeoutError` each. | Optional, for E2-T11 which adds the turn deadline: at the top of the `except`, `if (t := asyncio.current_task()) and t.cancelling(): raise asyncio.CancelledError`. |

## Retry runs
Real `LLMGateway.stream` over `httpx.MockTransport`; script /private/tmp/claude-501/s/498598513722/scratchpad/e2t6r2/probe.py. "close fails" = the body stream's `aclose` raises `httpx.ReadError`. `ans` = `delta0 cit0 delta1 cit1 usage done(stop)`. Second reply, where the first is a failure with a retry to check, is a good answer.

| case | role | expected (ticket Retry paragraph) | calls | gap s | events | ok |
|---|---|---|---|---|---|---|
| 400 close fails | answer | 1, UNAVAILABLE | 1 | - | error UNAVAILABLE | yes |
| 429 retry-after 1, close fails | answer | 2, >=1 s, answer | 2 | 1.003 | ans | yes |
| 429 retry-after 5, close fails | answer | 1, UNAVAILABLE | 1 | - | error UNAVAILABLE | yes |
| 500 close fails | answer | 2, >=0.3 s, answer | 2 | 0.303 | ans | yes |
| 500 close fails | degrade | 2, >=0.3 s, answer | 2 | 0.302 | ans | yes |
| 500 close fails | aux, offline | 1, UNAVAILABLE | 1 | - | error UNAVAILABLE | yes |
| 500 close fails twice | answer, degrade | 2, UNAVAILABLE | 2 | 0.30 | error UNAVAILABLE | yes |
| 500 close fails twice | aux, offline | 1, UNAVAILABLE | 1 | - | error UNAVAILABLE | yes |
| transport error on first try only | answer, degrade | 2, >=0.3 s, answer | 2 | 0.302 | ans | yes |
| transport error on first try only | aux, offline | 1, UNAVAILABLE | 1 | - | error UNAVAILABLE | yes |
| 500 then transport error | answer | 2, UNAVAILABLE | 2 | 0.302 | error UNAVAILABLE | yes |
| 429 ra 1 then transport error | answer | 2, UNAVAILABLE | 2 | 1.003 | error UNAVAILABLE | yes |
| transport error on both | answer | 2, UNAVAILABLE | 2 | 0.303 | error UNAVAILABLE | yes |
| transport error then 400 close fails | answer | 2, UNAVAILABLE | 2 | 0.301 | error UNAVAILABLE (log reason 400) | yes |
| transport error then 429 ra 5 close fails | answer | 2, UNAVAILABLE | 2 | 0.302 | error UNAVAILABLE (log reason 429) | yes |
| full answer, close error (body not read to EOF) | answer | 1, answer once | 1 | - | ans | yes |
| full answer, close error (read to EOF) | answer | 1, answer once | 1 | - | ans | yes |
| refusal, close error | answer | 1, refusal | 1 | - | refusal POLICY, done(refusal) | yes |
| refusal then drop, close error | answer | 1, INTERRUPTED | 1 | - | refusal POLICY, error UPSTREAM_INTERRUPTED | yes |
| content token then drop, close error | answer | 1, INTERRUPTED | 1 | - | error UPSTREAM_INTERRUPTED | yes |
| `aclose()` after first event, close raises | answer | 1, no exception | 1 | - | delta0 | yes |
| 200 drops before first token, close raises | answer | 2, >=0.3 s, answer | 2 | 0.303 | ans | yes |
| same, both tries | answer | 2, UNAVAILABLE | 2 | 0.303 | error UNAVAILABLE | yes |

## Checked and fine
- State across loop turns: `reason` is reset at gateway.py:64; when it is None the `except` writes both `delay` and `reason`, otherwise both were set in this turn (gateway.py:72-73). Rows "500 then transport error", "429 then transport error" and "transport error then 400/429" show the second try decided only by itself.
- Unchanged since 8d4aadf: `git diff --stat 8d4aadf..621d918` lists only gateway.py, types.py, test_retry.py, test_types.py. parser.py, openai_adapter.py and the prompt file are unchanged, so the first report's fuzz (16,166 cases, seed 20261230, 0 counterexamples) and request-body evidence still apply.
- types.py change is `hide_input_in_errors=True` only; no field, schema or body change.
- One way out, model ids, config, prompt version: the diff since 8d4aadf adds no provider call, model id or setting.
- `pytest tests/llm_gateway`: 135 passed.

## Not checked
- Money (reservation, settle, ledger): out of scope (E2-T7, E2-T11).
- Cache key, gate thresholds, eval honesty: no such code or files in this diff.
- Real OpenAI and a real Kong: stubs and a local socket only, UNVERIFIED (E9).
