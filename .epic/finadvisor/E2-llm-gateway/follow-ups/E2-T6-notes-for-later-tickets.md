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
