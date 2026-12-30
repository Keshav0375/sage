# Bind request_id and tenant_id before the rerank call

- type: story, epic: E2 (E2-T11, the chat route). Human only: no
- from: E2-T15/review.md (second review, f6c317d)

Why: `post_json` reads both ids from the structlog context. If they are not bound, the `llm.aux` generation has no request id and no tenant hash, and the ledger row lacks them too.
Do: in E2-T11 bind both before retrieval starts; test that a rerank request carries `X-FA-Request-Id` and `X-FA-Tenant-Hash`.
