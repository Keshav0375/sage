# E2-T16 notes for later tickets

- type: story, epic: E2, E7. Human only: no. Evidence: E2-T16/review.md, E2-T16/research.md. PR 548.

- E2-T12, T13, T17: a unit app that serves a `/v1/` path needs `app.state.settings`, because `src/api/edge.py` reads it per request. `build_app` of `tests/unit/test_chat_route.py` sets it.
- E2-T12, T13, T17: `MAX_MESSAGE_BYTES` is gone; the cap is `deps.settings.request_max_bytes`. The body limit counts the JSON too, so the longest message over HTTP is 16,370 bytes.
- E2-T12, T13, T17: a test client's `X-Request-Id` must be a canonical UUID, else it is replaced. More than 600 chat posts a minute on one app reach the fuse.
- E2-T13, any new log: `cache_logger_on_first_use=False` and `WriteLoggerFactory` belong together; the factory alone turns 9 unit tests red.
- E6-T2: `check_input` limit is bound to `request_max_bytes` already (E2-T11-e6-verifier-and-guard.md). Raising `REQUEST_MAX_BYTES` raises the question cap too; the OR-word search fails from about 14,600 words.
- E7 deploy: with `API_WORKERS` > 1, if every worker refuses to boot, uvicorn restarts them for ever and does not exit: alarm on readiness, not on the exit. The dev image and the compose override start one process and ignore `API_WORKERS`, but the fuse divides by it.
- E7: a `root_path` (nothing sets one today) would switch off the fuse and the body limit, because the edge tests the raw path. Test the path the router matches first.
- E7-T18: log the route template in place of the raw path, and drop exception text from `unhandled_error`.
- Arch (sage change after the run): `08-security-and-privacy.md` 8.3 row 4 should say that the api counts the bytes; Starlette `max_body_size` gives plain text or a 422.
- UNVERIFIED: shutdown with an open SSE stream and 2 workers against the 75 s grace; 2 workers under heavy load; the fuse values are an ESTIMATE.
