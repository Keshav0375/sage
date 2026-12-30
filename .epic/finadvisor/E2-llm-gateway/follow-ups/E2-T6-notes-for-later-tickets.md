# E2-T6 notes for later tickets

- type: story, epic: E2, human only: no (the E9 item needs a real OpenAI key). From E2-T6/research.md and research-check.md.

- E2-T11: its ticket omits `turn_id` and `max_completion_tokens` on `GatewayRequest`. Fill `turn_id`, set `max_completion_tokens`
  from `ANSWER_MAX_COMPLETION_TOKENS` and `model` from the setting of the role (a mismatch raises before any HTTP). Build one client
  with `build_http_client()` and close it. A turn can end `done(stop)` with no sentence; `usage` can be absent.
- E2-T8, E2-T9: use the `post_json` Protocol in `llm_gateway/types.py`, never `KongTransport` in `retrieval`. It never retries.
- E2-T12: Kong's own 429 looks like a provider 429; only its body ("API rate limit exceeded") tells them apart.
- E9-T1: the httpx default read timeout of 5 s can send a slow answer call twice (before the first token). Check it against real
  time to first token; also check that OpenAI accepts the exact body, and the order of the finish and usage chunks. All UNVERIFIED.
- E9-T1: the static policy is shorter than the ~1.8k tokens of arch 12.4; check that it reaches the minimum length for prompt caching (`tokens_cached_in` above 0 on a second call).
- E2-T11, E2-T12: when a turn stops early, close the stream (`contextlib.aclosing`), so the Kong connection is released at once; `stream` may be typed `AsyncGenerator` for that. Never log `repr(GatewayRequest)`: it holds the question and the passages.
- E2-T11: put `TURN_DEADLINE_S` around the stream; the gateway has no total time limit, only one per read.
- E2-T8, E2-T9: wrap `post_json` in `asyncio.timeout`; its `timeout_s` is per socket operation, not a total (measured: 4.5 s with 0.7).
- E2-T11: a caller cancel at the same moment as a response close that raises sends the call again and loses the cancel (stub only; 80 real-socket cancels did not hit it; E2-T6/review.md, gateway.py:74-79). Fix it with the turn deadline. `exc.errors()` of a request validation error still holds the input; log only the class.
