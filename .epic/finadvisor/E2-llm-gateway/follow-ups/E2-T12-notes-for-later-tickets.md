# E2-T12 notes for later tickets

- type: story, epic: E2 to E9. Human only: no (the E9 items need a real OpenAI key). Evidence: E2-T12/review.md, E2-T12/research.md, E2-T12/plan.md.

- E3: a turn can send `degraded(retrieval_only)` without `degraded(answer_model_unavailable)` before it, when luna is not tried. `error BUSY` is retryable: retry with a new `Idempotency-Key`.
- E4 to E6, the ticket that adds history summaries or the online judge: ask `gateway.optional_aux_allowed()` before each optional luna call; it has no caller today. In a process with no rerank and no degrade traffic (a worker), a luna level with no end time is never tested, so it can stay False for good: send a test call there or give the level an end.
- E5: a luna answer is saved and metered as `DEGRADE_MODEL` and is never cached, because the cache key names `ANSWER_MODEL`. Filter eval rows by model.
- E7: breaker, shed level and slot are per process; with `API_WORKERS` > 1 each worker has its own. The httpx pool has no connection limit now, so the slot (`LLM_MAX_INFLIGHT`) is the guard: check file descriptors and memory of the task size.
- E8: logs to build alarms on: `llm_degraded` (field `reason`) and `llm_call_failed`. There is no log for `Busy` beyond the failed turn.
- E9-T1, UNVERIFIED on live OpenAI and Kong: the `x-ratelimit-*` names and duration format, `error.code == "slow_down"`, `x-kong-response-latency` on Kong's own 429 and its absence on a provider 429.
- A `Busy` turn is saved as `failed` with the terra model id although no call went out (`pipeline.py`, about line 681).
- Next edit of `transport.py`: `post_json` reads a reply with no size cap; the 64 KB cap of a 429 body is checked after a chunk is decoded, so stacked gzip can pass it (measured 2.4 GB from 1.8 KB; only OpenAI or Kong can send it); no test covers a cut 429 body; a cancel one loop tick after the 1 s read limit can leave one pool connection active.
- Known limits: a low 200 that is newer than a 429 is ignored until the 429's end time; recovery without a header can take up to 10 s more when the test call was not sent; a tenant near its budget can get passages only when the top-up at the price of terra is refused, even if luna would fit.
